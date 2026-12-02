from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule
from logos_cdi.container import Container
from logos_cdi.resources import Service
from logos_cdi.references import Reference, Group, Class


class CLIModule(AbstractModule):

    def define_context(self, context: AbstractContext) -> AbstractContext:
        return context.nested(Container({
            'cli.argument_parser': Service('argparse.ArgumentParser', {}),
            'cli.command_delegator.class': Class('logos_cli.delegator.DelegatorCommand'),
            'cli.command': Service(Reference('cli.command_delegator.class'), {
                'argument_parser': Reference('cli.argument_parser'),
                'commands': Group(r'^cli\.command\:(?P<name>.*)')
            }),
            'cli.command:collect:skills': Service('logos_cli.collect.CollectSkillsCommand', {
                'application': Reference('application')
            }),
            'cli.command:dev:types:stub': Service('logos_cli.stubs.GenerateStubsCommand', {
                'application': Reference('application')
            }),
            'cli.command:dev:types:dump': Service('logos_cli.stubs.DumpTypesCommand', {
                'application': Reference('application')
            })
        }))
