from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule
from logos_cdi.builder import ContextBuilder
from logos_cdi.references import Reference, Group


class CLIModule(AbstractModule):

    def define_context(self, context: AbstractContext) -> AbstractContext:
        return ContextBuilder(context) \
            .add_service('cli.argument_parser', 'argparse.ArgumentParser') \
            .add_class('cli.command_delegator.class', 'logos_cli.delegator.DelegatorCommand') \
            .add_service('cli.command', Reference('cli.command_delegator.class'), {
                'argument_parser': Reference('cli.argument_parser'),
                'commands': Group(r'^cli\.command\:(?P<name>.*)')
            }) \
            .add_service('cli.command:collect:skills', 'logos_cli.collect.CollectSkillsCommand', {
                'application': Reference('application')
            }) \
            .build()
