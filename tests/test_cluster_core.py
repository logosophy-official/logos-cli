import json

from logos_cli.cluster.claim import Claim
from logos_cli.cluster.config import ClusterConfig
from logos_cli.cluster.envelope import CommandEnvelope
from logos_cli.cluster.heartbeat import Heartbeat
from logos_cli.cluster.keys import KeySpace
from logos_cli.cluster.node import NodeIdentity
from logos_cli.cluster.target import TargetMatcher
from logos_cli.cluster.transport import RedisTransport
from fake_redis import FakeRedis


def make_transport(fake=None, prefix='logos'):
    fake = fake or FakeRedis()
    keys = KeySpace(ClusterConfig(prefix=prefix))
    return RedisTransport(fake, keys), keys, fake


def test_config_defaults():
    config = ClusterConfig()
    assert config.redis_url == 'redis://localhost:6379/0'
    assert config.node_id is None
    assert config.prefix == 'logos'
    assert config.token == ''


def test_keys_monta_chaves_com_prefixo():
    keys = KeySpace(ClusterConfig(prefix='app'))
    assert keys.node('n1') == 'app:nodes:n1'
    assert keys.nodes_pattern() == 'app:nodes:*'
    assert keys.commands_stream() == 'app:cluster:commands'
    assert keys.results_stream('abc') == 'app:cluster:results:abc'
    assert keys.claim('abc') == 'app:claim:abc'


def test_envelope_roundtrip():
    envelope = CommandEnvelope(id='1', command='ping', args=['--target', 'x'], target='node:n1', sender='n2', token='t', ts=1.5)
    restored = CommandEnvelope.from_dict(json.loads(json.dumps(envelope.to_dict())))
    assert restored == envelope


def test_envelope_from_dict_tolerates_missing_fields():
    envelope = CommandEnvelope.from_dict({'id': '1', 'command': 'ping'})
    assert envelope.args == []
    assert envelope.target == 'all'


def test_node_identity_gera_id_e_tags():
    node = NodeIdentity(ClusterConfig(node_id=None, tags='web, gpu ,,db'))
    assert node.id and len(node.id) == 12
    assert node.tags == {'web', 'gpu', 'db'}
    assert node.hostname
    payload = node.payload()
    assert payload['id'] == node.id
    assert payload['tags'] == ['db', 'gpu', 'web']


def test_node_identity_usa_id_configurado():
    node = NodeIdentity(ClusterConfig(node_id='fixo'))
    assert node.id == 'fixo'


def test_target_matcher():
    node = NodeIdentity(ClusterConfig(node_id='n1', tags='web'))
    matcher = TargetMatcher(node)
    assert matcher.matches('all')
    assert matcher.matches('any')
    assert matcher.matches('node:n1')
    assert not matcher.matches('node:n2')
    assert matcher.matches('tag:web')
    assert not matcher.matches('tag:db')
    assert not matcher.matches('bogus:x')


def test_transport_set_and_list_nodes():
    transport, keys, fake = make_transport()
    transport.set_node('n1', {'id': 'n1', 'hostname': 'h1', 'tags': []}, ttl=30)
    transport.set_node('n2', {'id': 'n2', 'hostname': 'h2', 'tags': ['web']}, ttl=30)
    nodes = {n['id'] for n in transport.list_nodes()}
    assert nodes == {'n1', 'n2'}


def test_transport_node_expirado_nao_aparece():
    transport, keys, fake = make_transport()
    transport.set_node('n1', {'id': 'n1'}, ttl=30)
    import time
    fake.strings[keys.node('n1')] = ('{"id": "n1"}', time.time() - 1)  # expirado
    assert transport.list_nodes() == []


def test_transport_publish_read_ack_commands():
    transport, keys, fake = make_transport()
    transport.ensure_group('nodeA')
    transport.ensure_group('nodeA')  # BUSYGROUP tolerado
    transport.publish_command({'id': 'c1', 'command': 'ping'})
    transport.publish_command({'id': 'c2', 'command': 'ping'})
    messages = transport.read_commands(group='nodeA', consumer='nodeA', block_ms=0)
    assert [json.loads(f['data'])['id'] for _m, f in messages] == ['c1', 'c2']
    transport.ack('nodeA', messages[0][0])
    # grupo já consumiu: próxima leitura não repete
    assert transport.read_commands(group='nodeA', consumer='nodeA', block_ms=0) == []


def test_transport_cada_grupo_recebe_copia():
    transport, keys, fake = make_transport()
    transport.ensure_group('nodeA')
    transport.ensure_group('nodeB')
    transport.publish_command({'id': 'c1', 'command': 'ping'})
    assert len(transport.read_commands(group='nodeA', consumer='nodeA', block_ms=0)) == 1
    assert len(transport.read_commands(group='nodeB', consumer='nodeB', block_ms=0)) == 1


def test_transport_results_stream():
    transport, keys, fake = make_transport()
    transport.publish_result('c1', {'node': 'n1', 'ok': True})
    transport.publish_result('c1', {'node': 'n2', 'ok': False})
    messages = transport.read_results('c1', block_s=0)
    assert [json.loads(f['data'])['node'] for _m, f in messages] == ['n1', 'n2']


def test_transport_set_nx():
    transport, keys, fake = make_transport()
    assert transport.set_nx('k', 60) is True
    assert transport.set_nx('k', 60) is False


def test_claim_usa_chave_e_ttl():
    transport, keys, fake = make_transport()
    claim = Claim(transport, keys, ttl=60)
    assert claim.try_claim('c1') is True
    assert claim.try_claim('c1') is False
    assert keys.claim('c1') in fake.strings


def test_heartbeat_grava_payload_com_ts():
    transport, keys, fake = make_transport()
    node = NodeIdentity(ClusterConfig(node_id='n1', tags='web'))
    heartbeat = Heartbeat(transport, keys, node, ttl='30')
    heartbeat.beat()
    payload = json.loads(fake.get(keys.node('n1')))
    assert payload['id'] == 'n1'
    assert payload['tags'] == ['web']
    assert 'ts' in payload
