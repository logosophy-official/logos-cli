import argparse

from logos_cli.abstract import AbstractCommand


class RunCommand(AbstractCommand):
    """logos cluster run <comando> [args...] [--target T] [--timeout N]"""

    def __init__(self, context, splitter):
        super().__init__()
        self._context = context
        self._splitter = splitter

    def define_arguments(self, argument_parser: argparse.ArgumentParser) -> None:
        argument_parser.add_argument('remote')
        argument_parser.add_argument('rest', nargs=argparse.REMAINDER)
        super().define_arguments(argument_parser)

    def execute(self):
        flags, remote_args = self._splitter.split(list(self.arguments.rest))
        runner = self._context.get('cluster.runner')
        results = runner.run(
            self.arguments.remote,
            remote_args,
            target=flags.get('target', 'all'),
            timeout=flags.get('timeout', 10.0),
        )
        runner.print_results(results)
