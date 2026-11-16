from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule
from logos_cdi.container import Container
from logos_cdi.references import Reference, Group, Class, CurrentContext
from logos_cdi.resources import Service, Parameter


class ScheduleModule(AbstractModule):
    """Agendamentos (cron) distribuídos: jobs em HASH, lock SET NX PX garante execução única,
    o agent de qualquer node roda o Scheduler.tick() a cada ciclo."""

    def define_context(self, context: AbstractContext) -> AbstractContext:
        return context.nested(Container({
            'schedule.registry': Service('logos_cli.schedule.registry.ScheduleRegistry', {
                'transport': Reference('cluster.transport'),
                'keys': Reference('cluster.keys'),
            }),
            'schedule.lock': Service('logos_cli.schedule.lock.JobLock', {
                'transport': Reference('cluster.transport'),
                'keys': Reference('cluster.keys'),
            }),
            'schedule.scheduler': Service('logos_cli.schedule.scheduler.Scheduler', {
                'registry': Reference('schedule.registry'),
                'lock': Reference('schedule.lock'),
                'matcher': Reference('cluster.matcher'),
                'executor': Reference('cluster.executor'),
            }),
            'schedule.argsplitter.add': Service('logos_cli.argsplit.ArgsSplitter', {
                'flags': Parameter({'--name': str, '--target': str}),
            }),
            'schedule.delegator.class': Class('logos_cli.delegator.DelegatorCommand'),
            'cli.command:schedule': Service(Reference('schedule.delegator.class'), {
                'commands': Group(r'^cli\.command\:schedule\:(?P<name>.*)$'),
                'dest': 'subcommand',
            }),
            'cli.command:schedule:add': Service('logos_cli.schedule.cli.add.AddCommand', {
                'context': CurrentContext(),
                'ui': Reference('ui'),
                'splitter': Reference('schedule.argsplitter.add'),
            }),
            'cli.command:schedule:list': Service('logos_cli.schedule.cli.list.ListCommand', {
                'context': CurrentContext(),
                'ui': Reference('ui'),
            }),
            'cli.command:schedule:remove': Service('logos_cli.schedule.cli.remove.RemoveCommand', {
                'context': CurrentContext(),
                'ui': Reference('ui'),
            }),
            'cli.command:schedule:run': Service('logos_cli.schedule.cli.run.RunCommand', {
                'context': CurrentContext(),
            }),
            'cli.command:schedule:enable': Service('logos_cli.schedule.cli.state.EnableCommand', {
                'context': CurrentContext(),
                'ui': Reference('ui'),
            }),
            'cli.command:schedule:disable': Service('logos_cli.schedule.cli.state.DisableCommand', {
                'context': CurrentContext(),
                'ui': Reference('ui'),
            }),
        }))
