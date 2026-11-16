from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule
from logos_cdi.container import Container
from logos_cdi.references import Reference, Group, Class, CurrentContext
from logos_cdi.resources import Service, Parameter

from logos_cli.cluster.config import ClusterConfig
from logos_cli.cluster.node import NodeIdentity


class ClusterModule(AbstractModule):
    """Fundação do cluster. Toda a configuração entra pelo construtor (valores puros,
    sem leitura de env): quem quiser variáveis de ambiente, resolve antes de instanciar,
    ex.: ClusterModule(redis_url=os.environ.get('LOGOS_REDIS_URL', 'redis://localhost:6379/0')).

    O módulo monta os objetos de valor (ClusterConfig, NodeIdentity) uma única vez no
    construtor e os registra como Parameter — singleton por Application, sem cache global.
    """

    def __init__(self, redis_url: str = 'redis://localhost:6379/0', node_id: str = None, tags=None,
                 prefix: str = 'logos', token: str = '', heartbeat_ttl: int = 30, agent_block_ms: int = 5000):
        super().__init__()
        self._config = ClusterConfig(redis_url=redis_url, node_id=node_id, tags=tags, prefix=prefix, token=token)
        self._node = NodeIdentity(self._config)
        self._heartbeat_ttl = heartbeat_ttl
        self._agent_block_ms = agent_block_ms

    def define_context(self, context: AbstractContext) -> AbstractContext:
        return context.nested(Container({
            'cluster.config': Parameter(self._config),
            'cluster.node': Parameter(self._node),
            'cluster.keys': Service('logos_cli.cluster.keys.KeySpace', {
                'config': Reference('cluster.config'),
            }),
            'cluster.redis': Service('logos_cli.cluster.transport.RedisClient', {
                'config': Reference('cluster.config'),
            }),
            'cluster.transport': Service('logos_cli.cluster.transport.RedisTransport', {
                'client': Reference('cluster.redis'),
                'keys': Reference('cluster.keys'),
            }),
            'cluster.heartbeat': Service('logos_cli.cluster.heartbeat.Heartbeat', {
                'transport': Reference('cluster.transport'),
                'keys': Reference('cluster.keys'),
                'node': Reference('cluster.node'),
                'ttl': Parameter(self._heartbeat_ttl),
            }),
            'cluster.matcher': Service('logos_cli.cluster.target.TargetMatcher', {
                'node': Reference('cluster.node'),
            }),
            'cluster.claim': Service('logos_cli.cluster.claim.Claim', {
                'transport': Reference('cluster.transport'),
                'keys': Reference('cluster.keys'),
            }),
            'cluster.executor': Service('logos_cli.cluster.executor.LocalCommandExecutor', {
                'app': Reference('application'),
            }),
            'cluster.handler:__ping__': Service('logos_cli.cluster.dispatcher.PingHandler', {}),
            'cluster.dispatcher': Service('logos_cli.cluster.dispatcher.CommandDispatcher', {
                'node': Reference('cluster.node'),
                'config': Reference('cluster.config'),
                'matcher': Reference('cluster.matcher'),
                'claim': Reference('cluster.claim'),
                'executor': Reference('cluster.executor'),
                'transport': Reference('cluster.transport'),
                'handlers': Group(r'^cluster\.handler\:(?P<name>.*)$'),
            }),
            'cluster.collector': Service('logos_cli.cluster.collector.ResultCollector', {
                'transport': Reference('cluster.transport'),
                'keys': Reference('cluster.keys'),
            }),
            'cluster.runner': Service('logos_cli.cluster.runner.RemoteRunner', {
                'transport': Reference('cluster.transport'),
                'keys': Reference('cluster.keys'),
                'collector': Reference('cluster.collector'),
                'node': Reference('cluster.node'),
                'config': Reference('cluster.config'),
                'ui': Reference('ui'),
            }),
            'cluster.agent': Service('logos_cli.cluster.agent.Agent', {
                'node': Reference('cluster.node'),
                'transport': Reference('cluster.transport'),
                'heartbeat': Reference('cluster.heartbeat'),
                'dispatcher': Reference('cluster.dispatcher'),
                'block_ms': Parameter(self._agent_block_ms),
                'context': CurrentContext(),
            }),
            'cluster.argsplitter.run': Service('logos_cli.argsplit.ArgsSplitter', {
                'flags': Parameter({'--target': str, '--timeout': float}),
            }),
            'cluster.delegator.class': Class('logos_cli.delegator.DelegatorCommand'),
            'cli.command:cluster': Service(Reference('cluster.delegator.class'), {
                'commands': Group(r'^cli\.command\:cluster\:(?P<name>.*)$'),
                'dest': 'subcommand',
            }),
            'cli.command:cluster:nodes': Service('logos_cli.cluster.cli.nodes.NodesCommand', {
                'context': CurrentContext(),
                'ui': Reference('ui'),
            }),
            'cli.command:cluster:run': Service('logos_cli.cluster.cli.run.RunCommand', {
                'context': CurrentContext(),
                'splitter': Reference('cluster.argsplitter.run'),
            }),
            'cli.command:cluster:ping': Service('logos_cli.cluster.cli.ping.PingCommand', {
                'context': CurrentContext(),
            }),
            'cli.command:agent': Service('logos_cli.cluster.cli.agent_cmd.AgentCommand', {
                'context': CurrentContext(),
            }),
        }))
