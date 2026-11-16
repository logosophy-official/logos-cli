from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule
from logos_cdi.container import Container
from logos_cdi.references import Reference, Group, Class, CurrentContext
from logos_cdi.resources import Service, Parameter


class DaemonModule(AbstractModule):
    """Gerenciamento de daemons (estilo PM2, sem god): start/stop publica comandos internos
    na fila do cluster; o agent do node alvo spawna o worker local e faz babysit."""

    def define_context(self, context: AbstractContext) -> AbstractContext:
        return context.nested(Container({
            'daemon.registry': Service('logos_cli.daemon.registry.DaemonRegistry', {
                'transport': Reference('cluster.transport'),
                'keys': Reference('cluster.keys'),
            }),
            'daemon.spawner': Service('logos_cli.daemon.spawner.LocalSpawner', {}),
            'daemon.babysitter': Service('logos_cli.daemon.babysit.Babysitter', {
                'node': Reference('cluster.node'),
                'registry': Reference('daemon.registry'),
                'transport': Reference('cluster.transport'),
                'keys': Reference('cluster.keys'),
                'spawner': Reference('daemon.spawner'),
                'hb_ttl': Parameter(15),
            }),
            'cluster.handler:__daemon_spawn__': Service('logos_cli.daemon.handlers.SpawnHandler', {
                'node': Reference('cluster.node'),
                'registry': Reference('daemon.registry'),
                'spawner': Reference('daemon.spawner'),
            }),
            'cluster.handler:__daemon_stop__': Service('logos_cli.daemon.handlers.StopHandler', {
                'registry': Reference('daemon.registry'),
            }),
            'daemon.delegator.class': Class('logos_cli.delegator.DelegatorCommand'),
            'cli.command:daemon': Service(Reference('daemon.delegator.class'), {
                'commands': Group(r'^cli\.command\:daemon\:(?P<name>.*)$'),
                'dest': 'subcommand',
            }),
            'cli.command:daemon:start': Service('logos_cli.daemon.cli.start.StartCommand', {
                'context': CurrentContext(),
                'ui': Reference('ui'),
            }),
            'cli.command:daemon:stop': Service('logos_cli.daemon.cli.stop.StopCommand', {
                'context': CurrentContext(),
                'ui': Reference('ui'),
            }),
            'cli.command:daemon:restart': Service('logos_cli.daemon.cli.restart.RestartCommand', {
                'context': CurrentContext(),
                'ui': Reference('ui'),
            }),
            'cli.command:daemon:list': Service('logos_cli.daemon.cli.list.ListCommand', {
                'context': CurrentContext(),
                'ui': Reference('ui'),
            }),
            'cli.command:daemon:logs': Service('logos_cli.daemon.cli.logs.LogsCommand', {
                'context': CurrentContext(),
            }),
            'cli.command:daemon:delete': Service('logos_cli.daemon.cli.delete.DeleteCommand', {
                'context': CurrentContext(),
                'ui': Reference('ui'),
            }),
            'cli.command:daemon-worker': Service('logos_cli.daemon.cli.worker_cmd.WorkerCommand', {
                'context': CurrentContext(),
            }),
        }))
