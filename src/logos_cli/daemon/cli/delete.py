import argparse

from logos_cli.abstract import AbstractCommand
from logos_cli.cluster.protocol import STOP_COMMAND


class DeleteCommand(AbstractCommand):
    """logos daemon delete <name> — para se estiver rodando e remove do registro."""

    def __init__(self, context, ui):
        super().__init__()
        self._context = context
        self._ui = ui

    def define_arguments(self, argument_parser: argparse.ArgumentParser) -> None:
        argument_parser.add_argument('name')
        super().define_arguments(argument_parser)

    def execute(self):
        registry = self._context.get('daemon.registry')
        runner = self._context.get('cluster.runner')
        data = registry.get(self.arguments.name)
        if data is None:
            self._ui.err(f"daemon '{self.arguments.name}' não encontrado")
            return
        if data.get('status') == 'running' and data.get('node'):
            runner.run(STOP_COMMAND, [{'name': data['name']}], target=f"node:{data['node']}", timeout=5.0)
        registry.delete(self.arguments.name)
        self._ui.ok(f"{self.arguments.name}  deleted")
