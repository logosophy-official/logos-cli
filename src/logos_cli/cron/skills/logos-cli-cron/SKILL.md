---
name: logos-cli-cron
description: Load for scheduled tasks in logos — CronModule registers cron:register/executor/stop/remove/reactivate commands, cron.executor:<name> resources, pt-BR cron notation (5 fields, JAN-DEC, SUN-SAT, * / step, ranges), SQLite upsert repository, next execution via Cron.next.
---

# logos-cli: cron (tarefas agendadas)

## Ligando o módulo

```python
app = Application(modules=[CLIModule(), CronModule()])
```

`CronModule` registra os comandos `cron:register`, `cron:executor`,
`cron:stop`, `cron:remove`, `cron:reactivate` e o recurso
`cron_executors` (`Group(r'cron\\.executor:(?P<name>.*)')`).

## Executor (seu código agendado)

Registre um recurso `cron.executor:<tipo>` implementando `AbstractCronExecutor`:

```python
from logos_cdi.builder import ContextBuilder
from logos_cli.cron.abstract import AbstractCronExecutor

# no define_context do seu módulo (padrão ContextBuilder do logos-cdi 0.7+):
return ContextBuilder(context) \
    .add_service('cron.executor:backup', 'meu_pacote.cron.BackupExecutor') \
    .build()
```

`AbstractCronExecutor` exige `validate(configuration) -> dict[str, list[str]] | bool`
e `execute(configuration) -> dict`.

## Notação cron (pt-BR, 5 campos)

`minuto hora dia-do-mês mês dia-da-semana` — aceita `*`, `a-b`, `a-b/passo`,
nomes de mês `JAN..DEZ` e dia `DOM..SÁB` (inglês, 3 letras). Exemplos:

```
*/5 * * * *        # a cada 5 minutos
0 3 * * *          # todo dia às 03:00
0 0 1 * SEG        # dia 1 de cada mês, se segunda-feira (OR entre dia e dia-da-semana quando ambos não são *)
```

- `Cron.next(notation)` calcula a próxima execução; `CronError` (ValueError)
  é levantado com campo, valor e motivo em caso de notação inválida.

## Comandos

```bash
logos cron:register --name backup-diario --type backup --notation '0 3 * * *' --configuration '{"path": "/tmp"}'
logos cron:executor --limit 10 --concurrency 4   # roda os devidos (marca 'processing')
logos cron:stop --name backup-diario
logos cron:reactivate --name backup-diario
logos cron:remove --name backup-diario
```

- Repositório padrão: `cron.sqlite_repository` (`SQLiteCronRepository`,
  arquivo `./crons.sqlite`, WAL + `BEGIN IMMEDIATE`). O upsert
  `create_or_update` recalcula `next_execution` quando a notação muda e
  preserva os demais campos quando só o status muda.
