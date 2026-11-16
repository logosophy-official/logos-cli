from logos_cli.abstract import AbstractCommand
from argparse import ArgumentParser
from typing import Mapping


class DelegatorCommand(AbstractCommand):

    def __init__(self, argument_parser: ArgumentParser = None, commands: Mapping[str, AbstractCommand] = None, dest: str = 'command') -> None:
        super().__init__()
        self.commands = commands or {}
        self.dest = dest
        if argument_parser is not None:
            self.define_arguments(argument_parser)

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        subparsers = argument_parser.add_subparsers(dest=self.dest, required=True)
        for command, instance in self.commands.items():
            parser = subparsers.add_parser(command)
            instance.define_arguments(parser)
        super().define_arguments(argument_parser)

    def execute(self):
        selected = self.commands[getattr(self.arguments, self.dest)]
        selected.share_namespace(self.arguments)
        return selected.execute()