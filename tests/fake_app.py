from argparse import ArgumentParser

from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule, Application
from logos_cdi.builder import ContextBuilder

from logos_cli import CLIModule
from logos_cli.abstract import AbstractCommand


class PingCommand(AbstractCommand):

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        argument_parser.add_argument('--target', default='pong', type=str)
        super().define_arguments(argument_parser)

    def execute(self):
        message = f'ping:{self.arguments.target}'
        print(message)
        return message


class FakeModule(AbstractModule):

    def define_context(self, context: AbstractContext) -> AbstractContext:
        return ContextBuilder(context) \
            .add_service('cli.command:ping', 'fake_app.PingCommand') \
            .build()


app = Application(
    modules=[
        CLIModule(),
        FakeModule(),
    ]
)
