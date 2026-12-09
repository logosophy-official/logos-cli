from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule
from logos_cdi.builder import ContextBuilder
from logos_cdi.error import ResourceNotFoundException
from logos_cdi.references import Reference


class CronModule(AbstractModule):

    def __init__(self, cron_repository_reference: str = 'cron.sqlite_repository'):
        super().__init__()
        self.cron_repository_reference = cron_repository_reference

    def define_context(self, context: AbstractContext) -> AbstractContext:

        if context.has(self.cron_repository_reference):
            raise ResourceNotFoundException(self.cron_repository_reference, context)

        return ContextBuilder(context) \
            .add_group('cron_executors', r'cron\.executor:(?P<name>.*)') \
            .add_service('cron.sqlite_repository', 'logos_cli.cron.repository.SQLiteCronRepository', {
                'filename': './crons.sqlite',
                'cron': Reference('cron')
            }) \
            .add_service('cli.command:cron:executor', 'logos_cli.cron.command.CronExecutorCommand', {
                'executors': Reference('cron_executors'),
                'repository': Reference(self.cron_repository_reference)
            }) \
            .add_service('cli.command:cron:register', 'logos_cli.cron.command.CronRegisterCommand', {
                'executors': Reference('cron_executors'),
                'repository': Reference(self.cron_repository_reference)
            }) \
            .add_service('cli.command:cron:stop', 'logos_cli.cron.command.CronStatusCommand', {
                'repository': Reference(self.cron_repository_reference),
                'status': 'stopped'
            }) \
            .add_service('cli.command:cron:remove', 'logos_cli.cron.command.CronStatusCommand', {
                'repository': Reference(self.cron_repository_reference),
                'status': 'removed'
            }) \
            .add_service('cli.command:cron:reactivate', 'logos_cli.cron.command.CronStatusCommand', {
                'repository': Reference(self.cron_repository_reference),
                'status': 'waiting'
            }) \
            .add_service('cron', 'logos_cli.cron.cron.Cron') \
            .build()
