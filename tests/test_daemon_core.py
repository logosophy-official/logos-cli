import json

from logos_cli.cluster.keys import KeySpace
from logos_cli.cluster.config import ClusterConfig
from logos_cli.cluster.transport import RedisTransport
from logos_cli.daemon.babysit import Babysitter
from logos_cli.daemon.handlers import SpawnHandler, StopHandler
from logos_cli.daemon.registry import DaemonRegistry
from logos_cli.daemon.spec import DaemonSpec
from cluster_app import make_cluster_app
from fake_redis import FakeRedis


def make_parts(fake):
    keys = KeySpace(ClusterConfig())
    transport = RedisTransport(fake, keys)
    registry = DaemonRegistry(transport, keys)
    return keys, transport, registry


def test_spec_roundtrip():
    spec = DaemonSpec(name='api', command=['python', 'app.py'], target='tag:web', max_restarts=5)
    assert DaemonSpec.from_dict(json.loads(json.dumps(spec.to_dict()))) == spec


def test_registry_crud():
    keys, transport, registry = make_parts(FakeRedis())
    registry.save('a', {'name': 'a', 'status': 'pending'})
    registry.save('b', {'name': 'b', 'status': 'running'})
    assert registry.get('a')['status'] == 'pending'
    assert set(registry.all().keys()) == {'a', 'b'}
    registry.update('a', status='running', pid=123)
    assert registry.get('a') == {'name': 'a', 'status': 'running', 'pid': 123}
    registry.delete('a')
    assert registry.get('a') is None
    assert set(registry.all().keys()) == {'b'}


class FakeSpawner:
    def __init__(self):
        self.calls = []

    def spawn(self, name, command):
        self.calls.append((name, list(command)))
        return 9999


def make_app_with_daemon(fake, **cluster_kwargs):
    from logos_cli.daemon import DaemonModule
    return make_cluster_app(fake, cluster_kwargs=cluster_kwargs, modules=None) if False else _build(fake, cluster_kwargs)


def _build(fake, cluster_kwargs):
    from logos_cdi.application import Application
    from logos_cli import CLIModule
    from logos_cli.cluster import ClusterModule
    from logos_cli.daemon import DaemonModule
    from fake_app import FakeModule
    from cluster_app import FakeRedisModule
    return Application(modules=[
        CLIModule(), FakeModule(), ClusterModule(**(cluster_kwargs or {})), DaemonModule(), FakeRedisModule(fake),
    ])


def test_spawn_handler_salva_registro_e_retorna_pid():
    fake = FakeRedis()
    app = _build(fake, {'node_id': 'n1'})
    spawner = FakeSpawner()
    handler = SpawnHandler(app.get('cluster.node'), app.get('daemon.registry'), spawner)
    from logos_cli.cluster.envelope import CommandEnvelope
    envelope = CommandEnvelope(id='x', command='__daemon_spawn__',
                               args=[DaemonSpec(name='api', command=['sleep', '10']).to_dict()])
    result = handler(envelope)
    assert result['ok'] is True
    assert result['pid'] == 9999
    assert result['node'] == 'n1'
    saved = app.get('daemon.registry').get('api')
    assert saved['status'] == 'running'
    assert saved['node'] == 'n1'
    assert saved['pid'] == 9999
    assert spawner.calls == [('api', ['sleep', '10'])]


def test_stop_handler_marca_stopped():
    fake = FakeRedis()
    app = _build(fake, {'node_id': 'n1'})
    registry = app.get('daemon.registry')
    registry.save('api', {'name': 'api', 'status': 'running', 'pid': 424242})
    handler = StopHandler(registry)
    from logos_cli.cluster.envelope import CommandEnvelope
    result = handler(CommandEnvelope(id='x', command='__daemon_stop__', args=[{'name': 'api'}]))
    assert result['ok'] is True
    assert registry.get('api')['status'] == 'stopped'
    assert registry.get('api')['pid'] is None
    missing = handler(CommandEnvelope(id='y', command='__daemon_stop__', args=[{'name': 'zzz'}]))
    assert missing['ok'] is False


def test_babysit_respawna_quando_hb_expirou():
    fake = FakeRedis()
    app = _build(fake, {'node_id': 'n1'})
    keys = app.get('cluster.keys')
    transport = app.get('cluster.transport')
    registry = app.get('daemon.registry')
    registry.save('api', {'name': 'api', 'node': 'n1', 'status': 'running', 'command': ['sleep', '5'],
                          'max_restarts': 2, 'restarts': 0, 'pid': 1})
    spawner = FakeSpawner()
    sitter = Babysitter(app.get('cluster.node'), registry, transport, keys, spawner)
    actions = sitter.tick()
    assert actions == [{'action': 'respawn', 'name': 'api', 'pid': 9999, 'restarts': 1}]
    assert registry.get('api')['restarts'] == 1
    assert registry.get('api')['status'] == 'running'


def test_babysit_nao_respawna_com_hb_vivo():
    fake = FakeRedis()
    app = _build(fake, {'node_id': 'n1'})
    keys = app.get('cluster.keys')
    transport = app.get('cluster.transport')
    registry = app.get('daemon.registry')
    registry.save('api', {'name': 'api', 'node': 'n1', 'status': 'running', 'command': ['sleep', '5'], 'max_restarts': 2})
    transport.set_key(keys.daemon_hb('api'), '1', 15)
    sitter = Babysitter(app.get('cluster.node'), registry, transport, keys, FakeSpawner())
    assert sitter.tick() == []


def test_babysit_marca_dead_quando_esgota_restarts():
    fake = FakeRedis()
    app = _build(fake, {'node_id': 'n1'})
    keys = app.get('cluster.keys')
    transport = app.get('cluster.transport')
    registry = app.get('daemon.registry')
    registry.save('api', {'name': 'api', 'node': 'n1', 'status': 'running', 'command': ['sleep', '5'],
                          'max_restarts': 1, 'restarts': 1})
    sitter = Babysitter(app.get('cluster.node'), registry, transport, keys, FakeSpawner())
    actions = sitter.tick()
    assert actions[0]['action'] == 'dead'
    assert registry.get('api')['status'] == 'dead'


def test_babysit_respeita_grace_period_de_boot():
    import time
    fake = FakeRedis()
    app = _build(fake, {'node_id': 'n1'})
    keys = app.get('cluster.keys')
    registry = app.get('daemon.registry')
    registry.save('api', {'name': 'api', 'node': 'n1', 'status': 'running', 'command': ['sleep', '5'],
                          'max_restarts': 2, 'restarts': 0, 'started_at': time.time()})
    sitter = Babysitter(app.get('cluster.node'), registry, app.get('cluster.transport'), keys, FakeSpawner())
    assert sitter.tick() == []


def test_babysit_ignora_daemons_de_outros_nodes():
    fake = FakeRedis()
    app = _build(fake, {'node_id': 'n1'})
    registry = app.get('daemon.registry')
    registry.save('other', {'name': 'other', 'node': 'n2', 'status': 'running', 'command': ['x'], 'max_restarts': 5})
    sitter = Babysitter(app.get('cluster.node'), registry, app.get('cluster.transport'), app.get('cluster.keys'), FakeSpawner())
    assert sitter.tick() == []
