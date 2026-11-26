from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule
from logos_cdi.error import ResourceNotFoundException
from logos_cdi.resources import Service
from logos_cdi.references import Group, Reference
from logos_cdi.container import Container


class CronModule(AbstractModule):

    def __init__(self, cron_repository_reference: str = 'cron.sqlite_repository'):
        super().__init__()
        self.cron_repository_reference = cron_repository_reference

    def define_context(self, context: AbstractContext) -> AbstractContext:

        if context.has(self.cron_repository_reference):
            raise ResourceNotFoundException(self.cron_repository_reference, context)

        return context.nested(Container({
            "cron_executors": Group(r'cron\.executor:(?P<name>.*)'),
            'cron.sqlite_repository': Service('logos_cli.cron.repository.SQLiteCronRepository', {
                "filename": './crons.sqlite',
                "cron": Reference('cron')
            }),
            "cli.command:cron:executor": Service('logos_cli.cron.command.CronExecutorCommand', {
                "executors": Reference('cron_executors'),
                "repository": Reference(self.cron_repository_reference)
            }),
            "cli.command:cron:register": Service('logos_cli.cron.command.CronRegisterCommand', {
                "executors": Reference('cron_executors'),
                "repository": Reference(self.cron_repository_reference)
            }),
            "cli.command:cron:stop": Service('logos_cli.cron.command.CronStatusCommand', {
                "repository": Reference(self.cron_repository_reference),
                "status": 'stopped'
            }),
            "cli.command:cron:remove": Service('logos_cli.cron.command.CronStatusCommand', {
                "repository": Reference(self.cron_repository_reference),
                "status": 'removed'
            }),
            "cli.command:cron:reactivate": Service('logos_cli.cron.command.CronStatusCommand', {
                "repository": Reference(self.cron_repository_reference),
                "status": 'waiting'
            }),
            "cron": Service('logos_cli.cron.cron.Cron', {})
        }))