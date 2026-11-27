---
name: logos-cli-command
description: Load when creating a logos CLI command — extend AbstractCommand, define_arguments + execute, register as cli.command:<name> via Service in a CDI module, constructor injection through Service parameters.
---

# logos-cli: criar comandos

Comandos são recursos CDI no formato `cli.command:<nome>`, descobertos pelo
`DelegatorCommand` via `Group(r'^cli\\.command\\:(?P<name>.*)')`. O motor não
precisa ser alterado para adicionar comandos.

## Contrato do comando

```python
from argparse import ArgumentParser

from logos_cli.abstract import AbstractCommand


class PingCommand(AbstractCommand):

    def __init__(self, service):           # injeção pelo construtor (ver abaixo)
        super().__init__()
        self.service = service

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        argument_parser.add_argument('--target', default='pong')
        super().define_arguments(argument_parser)   # SEMPRE chamar o super no fim

    def execute(self) -> None:
        print(f'ping:{self.arguments.target}')
```

- `define_arguments` sempre termina com `super().define_arguments(parser)` —
  é isso que guarda o parser na property `arguments` (que usa
  `parse_known_args`, tolerando flags globais como `--app-url`).
- `execute()` é abstrato: toda subclasse precisa implementar.

## Registro no módulo CDI

```python
from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule
from logos_cdi.container import Container
from logos_cdi.resources import Service
from logos_cdi.references import Reference


class MeuModule(AbstractModule):

    def define_context(self, context: AbstractContext) -> AbstractContext:
        return context.nested(Container({
            'cli.command:ping': Service('meu_pacote.commands.PingCommand', {
                'service': Reference('meu_servico'),   # injeção por nome de recurso
            }),
        }))
```

- O segundo argumento do `Service` é o dicionário de parâmetros do
  construtor; use `Reference('nome.do.recurso')` para injetar outros recursos.
- O comando aparece no `logos --help` e roda com `logos ping --target x`.

## Testes

Monte a aplicação direto e execute o delegador:

```python
from logos_cdi.application import Application
from logos_cli import CLIModule

app = Application(modules=[CLIModule(), MeuModule()])
app.get('cli.command').execute()   # lê sys.argv
```
