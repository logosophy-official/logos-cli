import argparse

from logos_cli.abstract import AbstractCommand
from logos_cli.cluster.protocol import PING_COMMAND


class PingCommand(AbstractCommand):
    """logos cluster ping — round-trip para os agents do cluster (sem executar comando local)."""

    def __init__(self, context):
        super().__init__()
        self._context = context

    def define_arguments(self, argument_parser: argparse.ArgumentParser) -> None:
        argument_parser.add_argument('--target', default='all')
        argument_parser.add_argument('--timeout', type=float, default=10.0)
        super().define_arguments(argument_parser)

    def execute(self):
        runner = self._context.get('cluster.runner')
        results = runner.run(PING_COMMAND, [], target=self.arguments.target, timeout=self.arguments.timeout)
        runner.print_results(results)
