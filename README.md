# logos-cli

CLI genérico em Python construído sobre o **logos-cdi**, um container de injeção de
dependência (CDI) hierárquico — com um modo **cluster** (estilo PM2, sem god daemon):
comandos remotos, daemons e agendamentos distribuídos, coordenados por Redis.

O pacote `logos-cli` é o *motor*: ele descobre e executa comandos registrados como
recursos CDI (`cli.command:<nome>`) em qualquer aplicação Python que exponha uma
variável `app`.

## Instalação

Como biblioteca, no seu projeto (requer Python >= 3.14):

```bash
uv add logos-cli          # somente o motor de CLI
uv add "logos-cli[cluster]"   # + redis e croniter (cluster, daemons, schedule)
# ou
pip install logos-cli
```

Isso instala o comando `logos` no ambiente do projeto consumidor.

> A dependência `logos-cdi` vem do index privado
> `https://pypi.apkg.io/logos_cdi/simple` (configurado em `[tool.uv.sources]`
> deste `pyproject.toml`). Ao publicar publicamente, publique o `logos-cdi`
> no PyPI ou mantenha esse index configurado no consumidor.

Para desenvolver neste repositório:

```bash
uv sync
```

## Uso básico (motor de CLI)

```bash
logos <comando> [argumentos]
```

O comando `logos` carrega a aplicação apontada pela variável de ambiente
`LOGOS_APP_URL` no formato `modulo:variavel` (padrão: `main:app`), obtém a variável
`app` (uma `logos_cdi.application.Application`) e executa `app.get('cli.command').execute()`.

```bash
# usa o exemplo incluído neste repositório (examples/)
PYTHONPATH=examples logos hello --name Elielton
# Hello, Elielton

# aponta para a aplicação do seu próprio projeto
LOGOS_APP_URL=meu_projeto.main:app logos meu_comando --flag
```

O módulo indicado em `LOGOS_APP_URL` precisa estar importável (instalado ou no
`PYTHONPATH`), como em qualquer CLI de application (`flask --app`, etc.):

```bash
PYTHONPATH=. LOGOS_APP_URL=meu_app:app logos meu_comando
```

Sem subcomando, o argparse reporta erro (`the following arguments are required: command`).
`logos --help` lista todos os subcomandos descobertos.

## Cluster, daemons e schedule (modo PM2 distribuído)

Inclua os módulos na sua aplicação — **toda a configuração entra pelo construtor**
(se quiser ler de env, resolva antes de instanciar):

```python
# meu_projeto/main.py
from os import environ
from logos_cdi.application import Application
from logos_cli import CLIModule
from logos_cli.cluster import ClusterModule
from logos_cli.daemon import DaemonModule
from logos_cli.schedule import ScheduleModule

app = Application(modules=[
    CLIModule(),
    MeuModule(),  # seus comandos (cli.command:*)
    ClusterModule(
        redis_url=environ.get('LOGOS_REDIS_URL', 'redis://localhost:6379/0'),
        node_id=environ.get('LOGOS_NODE_ID'),        # senão, gera um id por máquina
        tags=environ.get('LOGOS_NODE_TAGS', ''),     # csv: "web,db"
        prefix=environ.get('LOGOS_KEY_PREFIX', 'logos'),
        token=environ.get('LOGOS_CLUSTER_TOKEN', ''),  # auth entre nodes
    ),
    DaemonModule(),
    ScheduleModule(),
])
```

### Como funciona (sem god daemon)

Cada node roda seu próprio agente leve; a coordenação é 100% via Redis:

```bash
logos agent          # heartbeat + consome comandos da fila + babysit + scheduler
```

```
logos agent (por node)
  ├─ heartbeat   → SET logos:nodes:<id> EX 30
  ├─ consumer    → XREADGROUP na stream logos:cluster:commands (grupo = próprio node_id,
  │                cada agent recebe cópia de tudo e filtra por target)
  ├─ babysit     → daemons locais sem heartbeat (fora do grace period) → respawn/dead
  └─ scheduler   → jobs devidos + lock SET NX PX → executa local
```

**Só um node executa cada comando/job**, sem coordenador central: `SET NX PX` no claim
(`--target any`) e no lock do job.

### Comandos

```bash
# cluster
logos cluster nodes                                  # nodes vivos (heartbeat)
logos cluster ping [--target all|node:<id>|tag:<t>] [--timeout N]
logos cluster run <comando> [args...] [--target T] [--timeout N]
# args do comando remoto vão após '--':
logos cluster run hello --timeout 5 -- --name Elielton

# daemons (processos em background, estilo PM2)
logos daemon start --name api --target node:<id> --restart 3 -- python -m meu_servico
logos daemon list                                    # status real (heartbeat vivo = running)
logos daemon logs api [-n 100] [--follow]
logos daemon stop api | --all
logos daemon restart api
logos daemon delete api

# agendamentos (cron de 5 campos, via croniter)
logos schedule add "*/5 * * * *" --name ping5 --target any -- ping --target agendado
logos schedule list
logos schedule run ping5        # executa agora (remoto, via fila)
logos schedule disable ping5 | enable ping5 | remove ping5
```

Saídas formatadas via **rich** (`logos_cli/ui.py`): `cluster nodes`, resultados de `cluster run/ping`, `daemon list` e `schedule list` viram tabelas; sucessos/erros saem com `ok`/`erro` coloridos.

### Chaves Redis (prefixo configurável, padrão `logos:`)

| Chave | Tipo | Uso |
|---|---|---|
| `logos:nodes:<id>` | String EX 30 | heartbeat dos nodes |
| `logos:cluster:commands` | Stream | fila de comandos remotos |
| `logos:cluster:results:<id>` | Stream | resultados por comando |
| `logos:claim:<id>` | String SET NX PX | claim de comando `--target any` |
| `logos:daemons` | Hash | estado dos daemons (um field por daemon, JSON) |
| `logos:daemon:hb:<name>` | String EX 15 | heartbeat do worker vivo |
| `logos:logs:<name>` | Stream | logs do daemon |
| `logos:schedule` | Hash | jobs agendados |
| `logos:lock:job:<id>` | String SET NX PX | lock de execução do job |

### Fluxos

```
cluster run:  cliente XADD na fila → agents filtram por target (claim se 'any')
              → executam local (argv patch + captura de stdout) → XADD resultado
              → cliente agrega e imprime  node | status | output

daemon start: grava 'pending' no hash + publica __daemon_spawn__ ao node alvo
              → agent alvo spawna subprocesso `logos daemon-worker --name N -- <cmd>`
              → worker bombeia stdout p/ stream de logs + heartbeat; SIGTERM mata o filho
              → babysit do agent respawna se o hb expirou (até --restart), senão 'dead'

schedule:     add grava job com next_run (croniter) → todo agent varre jobs devidos
              → lock garante unicidade → node vencedor executa local → grava last_run/next_run
```

Sem o pacote `redis` instalado, o CLI local continua funcionando; comandos de
cluster/daemon/schedule falham com erro claro (`instale o extra logos-cli[cluster]`).

## Arquitetura do motor

```
logos (entry point: logos_cli.management:main)
  → management.main()
      → LOGOS_APP_URL (ex: "main:app") → import_module + getattr → app
        → app.get('cli.command').execute()
          → DelegatorCommand (argparse com subparsers)
              → commands: Group(r'^cli\.command\:(?P<name>[^:]+)$')  ← grupos de 1º nível
                  → se o comando é outro DelegatorCommand, ele varre
                    Group(r'^cli\.command\:<grupo>\:(?P<name>.*)$')  ← subcomandos aninhados
```

Subcomandos aninhados (ex.: `logos daemon start`) são grupos: registre
`cli.command:daemon` como um `DelegatorCommand` com `Group(r'^cli\.command\:daemon\:(?P<name>.*)$')`
e os filhos como `cli.command:daemon:start`, `cli.command:daemon:stop`, etc.

### Componentes

| Arquivo | Papel |
|---------|-------|
| `src/logos_cli/management.py` | Entry point `logos`. Resolve `LOGOS_APP_URL` e chama `app.get('cli.command').execute()` |
| `src/logos_cli/__init__.py` | `CLIModule`: registra o parser, a classe do delegador e o `cli.command` raiz |
| `src/logos_cli/delegator.py` | `DelegatorCommand`: subparser por comando; `dest` configurável; compartilha o namespace parseado com o filho |
| `src/logos_cli/abstract.py` | `AbstractCommand`: base — `define_arguments(parser)` + `arguments` + `execute()` abstrato |
| `src/logos_cli/argsplit.py` | `ArgsSplitter` (recurso CDI): separa flags de um REMAINDER cru (usado por `cluster run` / `schedule add`) |
`
| `src/logos_cli/ui.py` | `Ui` (recurso CDI `ui`: tabelas/cores via rich) |
| `src/logos_cli/store.py` | `HashStore`: store genérico (hash Redis, valor JSON) — base de DaemonRegistry/ScheduleRegistry |
| `src/logos_cli/cluster/` | `ClusterModule` + config/keys/envelope/node/target/transport/heartbeat/claim/executor/dispatcher/collector/runner/agent |
| `src/logos_cli/daemon/` | `DaemonModule` + spec/registry/spawner/handlers/babysit/worker |
| `src/logos_cli/schedule/` | `ScheduleModule` + job/cron/lock/registry/scheduler |
| `examples/main.py` + `examples/example.py` | Exemplo de consumidor (não empacotado na lib) |

### Como adicionar um comando na sua aplicação

Crie um módulo CDI que registre o comando como `cli.command:<nome>`:

```python
from argparse import ArgumentParser
from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule
from logos_cdi.container import Container
from logos_cdi.resources import Service
from logos_cli.abstract import AbstractCommand


class PingCommand(AbstractCommand):
    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        argument_parser.add_argument('--target', default='pong')
        super().define_arguments(argument_parser)

    def execute(self):
        print(f'ping:{self.arguments.target}')


class MeuModule(AbstractModule):
    def define_context(self, context: AbstractContext) -> AbstractContext:
        return context.nested(Container({
            'cli.command:ping': Service('meu_projeto.comandos.PingCommand', {}),
        }))
```

E exponha a aplicação:

```python
# meu_projeto/main.py
from logos_cdi.application import Application
from logos_cli import CLIModule
from meu_projeto.comandos import MeuModule

app = Application(modules=[CLIModule(), MeuModule()])
```

```bash
LOGOS_APP_URL=meu_projeto.main:app logos ping --target teste
# ping:teste
```

Não é preciso alterar o delegador: o `Group` varre o contexto (e os pais) e agrupa
automaticamente todos os recursos que casam com o padrão. Esse mesmo comando vira
disponível no cluster: `logos cluster run ping --target all -- --target teste`.

## Desenvolvimento

```bash
uv run pytest          # roda a suíte de testes (tests/)
uv run pytest -q       # silencioso
```

A suíte cobre o motor (`AbstractCommand`, `DelegatorCommand`, `CLIModule`), o cluster
(transport, dispatcher, agent, runner — com um `FakeRedis` em memória que imita o
formato real do redis-py), daemons (registry, handlers, babysit, worker) e schedule
(cron, lock, scheduler), além de testes de CLI. Nada depende de um Redis real.

## Estrutura

```
src/
└── logos_cli/
    ├── __init__.py          # CLIModule + __version__
    ├── management.py        # entry point `logos`
    ├── abstract.py          # AbstractCommand
    ├── delegator.py         # DelegatorCommand (suporta subcomandos aninhados)
    ├── argsplit.py          # ArgsSplitter (flags vs REMAINDER)
    ├── store.py             # HashStore genérico
    ├── cluster/             # ClusterModule + transporte/agente/comandos de cluster
    ├── daemon/              # DaemonModule + worker/babysit/comandos de daemon
    └── schedule/            # ScheduleModule + cron/lock/scheduler/comandos de schedule
examples/                    # exemplo de consumidor (não empacotado)
tests/                       # suíte pytest (FakeRedis em memória)
```

## Dependências

- [`logos-cdi`](https://pypi.apkg.io/logos_cdi/simple) — container CDI hierárquico
  (Application, módulos, contextos aninhados, `Service`/`Parameter`/`Reference`/`Group`)
- [`rich`](https://rich.readthedocs.io) — output formatado (tabelas, cores)
- Extra `cluster`: `redis>=5` (transporte) e `croniter>=2` (agendamentos)
- Python >= 3.14, gerenciado com `uv`
