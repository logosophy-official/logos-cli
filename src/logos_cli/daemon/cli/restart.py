import argparse

from logos_cli.abstract import AbstractCommand
from logos_cli.cluster.protocol import SPAWN_COMMAND, STOP_COMMAND
from logos_cli.daemon.spec import DaemonSpec


class RestartCommand(AbstractCommand):
    """logos daemon restart <name> — stop + start no mesmo node, com a mesma spec."""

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
        target = f"node:{data.get('node')}" if data.get('node') else 'all'
        runner.run(STOP_COMMAND, [{'name': data['name']}], target=target, timeout=5.0)
        spec = DaemonSpec(name=data['name'], command=list(data.get('command', [])),
                          target=target, max_restarts=int(data.get('max_restarts', 3)))
        results = runner.run(SPAWN_COMMAND, [spec.to_dict()], target=target, timeout=5.0)
        for result in results:
            if result.get('ok'):
                self._ui.ok(f"{data['name']}  pid={result.get('pid')}  node={result.get('node')}")
            else:
                self._ui.err(f"{data['name']}  {result.get('error', 'erro')}")
        if not results:
            self._ui.info(f"{data['name']}  pending (nenhum node respondeu)")
