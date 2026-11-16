import argparse
import os

from logos_cli.abstract import AbstractCommand
from logos_cli.cluster.protocol import SPAWN_COMMAND
from logos_cli.daemon.spec import DaemonSpec


class StartCommand(AbstractCommand):
    """logos daemon start [--name N] [--target T] [--restart N] [--instances N] -- <comando do processo>"""

    def __init__(self, context, ui):
        super().__init__()
        self._context = context
        self._ui = ui

    def define_arguments(self, argument_parser: argparse.ArgumentParser) -> None:
        argument_parser.add_argument('rest', nargs=argparse.REMAINDER)
        argument_parser.add_argument('--name', default=None)
        argument_parser.add_argument('--target', default='any')
        argument_parser.add_argument('--restart', type=int, default=3, dest='max_restarts')
        argument_parser.add_argument('--instances', type=int, default=1)
        super().define_arguments(argument_parser)

    def execute(self):
        rest = list(self.arguments.rest)
        command = rest[1:] if rest and rest[0] == '--' else rest
        if not command:
            self._ui.err('informe o comando do processo após -- (ex.: logos daemon start -- python app.py)')
            return
        registry = self._context.get('daemon.registry')
        runner = self._context.get('cluster.runner')
        base_name = self.arguments.name or os.path.basename(command[0])
        instances = self.arguments.instances
        for index in range(instances):
            name = base_name if instances == 1 else f'{base_name}-{index + 1}'
            spec = DaemonSpec(name=name, command=command, target=self.arguments.target,
                              max_restarts=self.arguments.max_restarts)
            registry.save(name, {**spec.to_dict(), 'status': 'pending'})
            results = runner.run(SPAWN_COMMAND, [spec.to_dict()], target=self.arguments.target, timeout=5.0)
            for result in results:
                if result.get('ok'):
                    self._ui.ok(f"{name}  pid={result.get('pid')}  node={result.get('node')}")
                else:
                    self._ui.err(f"{name}  {result.get('error', 'erro')}")
            if not results:
                self._ui.info(f"{name}  pending (nenhum node respondeu)")
