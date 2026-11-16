import argparse

from logos_cli.abstract import AbstractCommand


class LogsCommand(AbstractCommand):
    """logos daemon logs <name> [-n N] [--follow] — lê a stream de logs do daemon."""

    def __init__(self, context):
        super().__init__()
        self._context = context

    def define_arguments(self, argument_parser: argparse.ArgumentParser) -> None:
        argument_parser.add_argument('name')
        argument_parser.add_argument('-n', '--lines', type=int, default=100)
        argument_parser.add_argument('--follow', action='store_true')
        super().define_arguments(argument_parser)

    def execute(self):
        transport = self._context.get('cluster.transport')
        name = self.arguments.name
        messages = transport.read_logs(name, count=self.arguments.lines)
        last_id = '0-0'
        for message_id, fields in reversed(messages):
            last_id = message_id
            print(fields.get('line', ''))
        if self.arguments.follow:
            self._follow(transport, name, last_id)

    def _follow(self, transport, name: str, after: str) -> None:
        try:
            while True:
                messages = transport.tail_logs(name, after=after, block_s=1.0)
                for message_id, fields in messages:
                    after = message_id
                    print(fields.get('line', ''))
        except KeyboardInterrupt:
            pass
