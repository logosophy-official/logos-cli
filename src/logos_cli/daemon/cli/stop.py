import argparse

from logos_cli.abstract import AbstractCommand
from logos_cli.cluster.protocol import STOP_COMMAND


class StopCommand(AbstractCommand):
    """logos daemon stop <name> | --all — envia stop ao node que possui o daemon."""

    def __init__(self, context, ui):
        super().__init__()
        self._context = context
        self._ui = ui

    def define_arguments(self, argument_parser: argparse.ArgumentParser) -> None:
        argument_parser.add_argument('name', nargs='?', default=None)
        argument_parser.add_argument('--all', action='store_true')
        super().define_arguments(argument_parser)

    def execute(self):
        registry = self._context.get('daemon.registry')
        runner = self._context.get('cluster.runner')
        daemons = registry.all()
        if self.arguments.all:
            selected = list(daemons.values())
        elif self.arguments.name:
            selected = [daemons[self.arguments.name]] if self.arguments.name in daemons else []
            if not selected:
                self._ui.err(f"daemon '{self.arguments.name}' não encontrado")
                return
        else:
            self._ui.err('informe <name> ou --all')
            return
        for data in selected:
            target = f"node:{data.get('node')}" if data.get('node') else 'all'
            results = runner.run(STOP_COMMAND, [{'name': data['name']}], target=target, timeout=5.0)
            for result in results:
                if result.get('ok'):
                    self._ui.ok(f"{data['name']}  stopped  node={result.get('node')}")
                else:
                    self._ui.err(f"{data['name']}  {result.get('error', 'erro')}")
            if not results:
                self._ui.info(f"{data['name']}  stop enviado (sem resposta)")
