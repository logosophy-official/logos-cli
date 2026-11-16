from logos_cdi.application import Application

from logos_cli import CLIModule
from logos_cli.cluster import ClusterModule
from cluster_app import FakeRedisModule
from fake_redis import FakeRedis


def make_app(**kwargs):
    return Application(modules=[
        CLIModule(),
        ClusterModule(**kwargs),
        FakeRedisModule(FakeRedis()),
    ])


def test_construtor_define_valores_de_conexao():
    app = make_app(redis_url='redis://other:6379/9', node_id='fixo', tags=['web', 'db'],
                   prefix='app', token='tok', heartbeat_ttl=10, agent_block_ms=100)
    config = app.get('cluster.config')
    assert config.redis_url == 'redis://other:6379/9'
    assert config.node_id == 'fixo'
    assert config.prefix == 'app'
    assert config.token == 'tok'
    assert app.get('cluster.node').id == 'fixo'
    assert app.get('cluster.node').tags == {'web', 'db'}
    assert app.get('cluster.keys').commands_stream() == 'app:cluster:commands'
    assert app.get('cluster.heartbeat')._ttl == 10
    assert app.get('cluster.agent')._block_ms == 100


def test_defaults_quando_nada_passado():
    app = make_app()
    config = app.get('cluster.config')
    assert config.redis_url == 'redis://localhost:6379/0'
    assert config.prefix == 'logos'
    assert config.token == ''
    assert app.get('cluster.agent')._block_ms == 5000


def test_tags_aceita_string_ou_lista():
    app = make_app(node_id='str-tags', tags='a, b ,c')
    assert app.get('cluster.node').tags == {'a', 'b', 'c'}
    app2 = make_app(node_id='lista-tags', tags=['x', 'y'])
    assert app2.get('cluster.node').tags == {'x', 'y'}
