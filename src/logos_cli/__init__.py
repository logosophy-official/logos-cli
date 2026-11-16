from importlib.metadata import version as _pkg_version

from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule
from logos_cdi.container import Container
from logos_cdi.resources import Service
from logos_cdi.references import Reference, Group, Class

__version__ = _pkg_version('logos-cli')


class CLIModule(AbstractModule):

    def define_context(self, context: AbstractContext) -> AbstractContext:
        return context.nested(Container({
            'ui': Service('logos_cli.ui.Ui', {}),
            'cli.argument_parser': Service('argparse.ArgumentParser', {}),
            'cli.command_delegator.class': Class('logos_cli.delegator.DelegatorCommand'),
            'cli.command': Service(Reference('cli.command_delegator.class'), {
                'argument_parser': Reference('cli.argument_parser'),
                'commands': Group(r'^cli\.command\:(?P<name>[^:]+)$')
            })
        }))
