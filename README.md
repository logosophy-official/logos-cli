# logos-cli

CLI genérico em Python construído sobre o **logos-cdi**, um container de injeção de
dependência (CDI) hierárquico. O pacote `logos-cli` é o *motor*: ele descobre e
executa comandos registrados como recursos CDI (`cli.command:<nome>`) em qualquer
aplicação Python que exponha uma variável `app`.

## Instalação

Como biblioteca, no seu projeto (requer Python >= 3.14):

```bash
uv add logos-cli
# ou
pip install logos-cli
```

Isso instala o comando `logos` no ambiente do projeto consumidor.

> A dependência `logos-cdi` vem do index privado do Gemfury
> `https://pypi.fury.io/logosophy/` (configurado em `[tool.uv.sources]`
> deste `pyproject.toml`). Consumidores precisam de um token de acesso
> (ex.: `UV_INDEX_FURY_USERNAME=<token>` com senha vazia) ou do index
> configurado com as credenciais.

Para desenvolver neste repositório:

```bash
uv sync
```

## Uso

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

# coleta as skills dos módulos do projeto e do logos-cdi (IAs usam no projeto)
logos collect:skills         # copia para <raiz do projeto>/.agents/skills/
logos collect:skills --force # sobrescreve skills já existentes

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

## Arquitetura

```
logos (entry point: logos_cli.management:main)
  → management.main()
      → LOGOS_APP_URL (ex: "main:app") → import_module + getattr → app
        → app.get('cli.command').execute()
          → DelegatorCommand (argparse com subparsers)
              → commands: Group(r'^cli\.command\:(?P<name>.*)')  ← descobre todos os cli.command:*
                  → AbstractCommand.execute() do comando escolhido
```

### Componentes

| Arquivo | Papel |
|---------|-------|
| `src/logos_cli/management.py` | Entry point `logos`. Resolve `LOGOS_APP_URL` e chama `app.get('cli.command').execute()` |
| `src/logos_cli/__init__.py` | `CLIModule`: registra no container CDI (via `ContextBuilder`) o parser (`cli.argument_parser`), a classe do delegador e o `cli.command` (delegador com o `Group` de comandos) |
| `src/logos_cli/delegator.py` | `DelegatorCommand`: cria um subparser do argparse por comando e delega a execução ao comando selecionado |
| `src/logos_cli/abstract.py` | `AbstractCommand`: base dos comandos — `define_arguments(parser)` + `arguments` (parse do argv) + `execute()` abstrato |
| `src/logos_cli/collect.py` | `CollectSkillsCommand` (`logos collect:skills`): coleta skills empacotadas nos módulos da aplicação e no `logos-cdi` (`<dirname>/skills/<slug>/`, via `module.dirname`) e copia para `.agents/skills/<slug>/` na raiz do projeto |
| `src/logos_cli/cron/` | `CronModule` (opcional): agendador cron em SQLite — parser de notação, cálculo de próxima execução, repositório concorrente (WAL) e comandos `cron:register`, `cron:executor`, `cron:stop`, `cron:remove`, `cron:reactivate`; executores são registrados como `cron.executor:<tipo>` |
| `examples/main.py` + `examples/example.py` | Exemplo de consumidor: `ExampleModule` registra `cli.command:hello` e `main.py` expõe a variável `app` (não é empacotado na lib) |

### Como adicionar um comando na sua aplicação

Crie um módulo CDI que registre o comando como `cli.command:<nome>`:

```python
from argparse import ArgumentParser
from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule
from logos_cdi.builder import ContextBuilder
from logos_cli.abstract import AbstractCommand


class PingCommand(AbstractCommand):
    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        argument_parser.add_argument('--target', default='pong')
        super().define_arguments(argument_parser)

    def execute(self):
        print(f'ping:{self.arguments.target}')


class MeuModule(AbstractModule):
    def define_context(self, context: AbstractContext) -> AbstractContext:
        return ContextBuilder(context) \
            .add_service('cli.command:ping', 'meu_projeto.comandos.PingCommand') \
            .build()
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

Não é preciso alterar o delegador: o `Group(r'^cli\.command\:(?P<name>.*)')` varre
o contexto (e os pais) e agrupa automaticamente todos os recursos que casam com o padrão.

## Desenvolvimento

```bash
uv run pytest          # roda a suíte de testes (tests/)
uv run pytest -v       # verboso
```

A suíte cobre `AbstractCommand`, `DelegatorCommand`, o `CLIModule`/container CDI,
`management.main()` (incl. `LOGOS_APP_URL`), o exemplo `hello` e testes end-to-end
via subprocess.

## Estrutura

```
src/
└── logos_cli/               # o pacote instalável (somente isto vai para o wheel)
    ├── __init__.py          # CLIModule (ContextBuilder)
    ├── management.py        # entry point `logos`
    ├── abstract.py          # AbstractCommand
    ├── delegator.py         # DelegatorCommand
    ├── collect.py           # collect:skills
    ├── skills/              # skills empacotadas (command, app, collect-skills)
    └── cron/                # CronModule: agendador em SQLite (opcional)
examples/                    # exemplo de consumidor (não empacotado)
tests/                       # suíte pytest
```

## Dependências

- [`logos-cdi`](https://pypi.fury.io/logosophy/) — container CDI hierárquico (index privado Gemfury)
  (Application, módulos, contextos aninhados, `Service`/`Parameter`/`Reference`/`Group`,
  `ContextBuilder` no `define_context` — padrão recomendado desde o logos-cdi 0.7)
- Python >= 3.14, gerenciado com `uv`
