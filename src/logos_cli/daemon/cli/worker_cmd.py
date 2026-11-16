import argparse

from logos_cli.abstract import AbstractCommand
from logos_cli.daemon.worker import DaemonWorker


class WorkerCommand(AbstractCommand):
    """logos daemon-worker --name N -- <comando> — processo interno que roda o daemon local."""

    def __init__(self, context):
        super().__init__()
        self._context = context

    def define_arguments(self, argument_parser: argparse.ArgumentParser) -> None:
        argument_parser.add_argument('--name', required=True)
        argument_parser.add_argument('rest', nargs=argparse.REMAINDER)
        super().define_arguments(argument_parser)

    def execute(self):
        rest = list(self.arguments.rest)
        command = rest[1:] if rest and rest[0] == '--' else rest
        worker = DaemonWorker(
            name=self.arguments.name,
            command=command,
            transport=self._context.get('cluster.transport'),
            keys=self._context.get('cluster.keys'),
            registry=self._context.get('daemon.registry'),
        )
        return worker.run()
