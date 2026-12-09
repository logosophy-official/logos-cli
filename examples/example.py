from argparse import ArgumentParser

from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule
from logos_cdi.builder import ContextBuilder

from logos_cli.abstract import AbstractCommand


class HelloCommand(AbstractCommand):

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        argument_parser.add_argument('--name', default='Anonymous', type=str)
        super().define_arguments(argument_parser)

    def execute(self) -> None:
        print('Hello,', self.arguments.name)


class ExampleModule(AbstractModule):

    def define_context(self, context: AbstractContext) -> AbstractContext:
        return ContextBuilder(context) \
            .add_service('cli.command:hello', 'example.HelloCommand') \
            .build()
