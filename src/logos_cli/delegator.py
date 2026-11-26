from logos_cli.abstract import AbstractCommand
from argparse import ArgumentParser
from typing import Mapping


class DelegatorCommand(AbstractCommand):

    def __init__(self, argument_parser: ArgumentParser, commands: Mapping[str, AbstractCommand]) -> None:
        super().__init__()
        self.commands = commands
        self.define_arguments(argument_parser)

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        subparsers = argument_parser.add_subparsers(dest='command', required=True)
        for command, instance in self.commands.items():
            parser = subparsers.add_parser(command)
            instance.define_arguments(parser)
        super().define_arguments(argument_parser)

    def execute(self):
        return self.commands[self.arguments.command].execute()

