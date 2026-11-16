import json
import sys

from logos_cli.delegator import DelegatorCommand
from cluster_app import make_cluster_app
from fake_redis import FakeRedis


def run_cli(app, monkeypatch, argv):
    monkeypatch.setattr(sys, 'argv', argv)
    return app.get('cli.command').execute()


def test_delegator_raiz_tem_grupo_cluster_aninhado():
    app = make_cluster_app(FakeRedis())
    root = app.get('cli.command')
    assert set(root.commands.keys()) == {'ping', 'cluster', 'agent'}
    assert isinstance(root.commands['cluster'], DelegatorCommand)
    assert set(root.commands['cluster'].commands.keys()) == {'nodes', 'ping', 'run'}


def test_cli_cluster_nodes_lista_nodes_online(capsys, monkeypatch):
    fake = FakeRedis()
    app = make_cluster_app(fake)
    transport = app.get('cluster.transport')
    transport.set_node('aaa', {'id': 'aaa', 'hostname': 'host-a', 'tags': ['web']}, ttl=30)
    transport.set_node('bbb', {'id': 'bbb', 'hostname': 'host-b', 'tags': []}, ttl=30)
    run_cli(app, monkeypatch, ['logos', 'cluster', 'nodes'])
    out = capsys.readouterr().out
    assert 'aaa' in out and 'host-a' in out and 'web' in out
    assert 'bbb' in out


def test_cli_cluster_nodes_vazio(capsys, monkeypatch):
    app = make_cluster_app(FakeRedis())
    run_cli(app, monkeypatch, ['logos', 'cluster', 'nodes'])
    assert 'no nodes online' in capsys.readouterr().out


def test_cli_cluster_run_publica_comando_remoto(monkeypatch):
    fake = FakeRedis()
    app = make_cluster_app(fake)
    run_cli(app, monkeypatch, ['logos', 'cluster', 'run', 'ping', '--timeout', '0.1', '--', '--target', 'e2e'])
    keys = app.get('cluster.keys')
    messages = fake.xread({keys.commands_stream(): '0-0'}) or []
    entries = [e for _s, msgs in messages for _i, e in msgs]
    assert len(entries) == 1
    envelope = json.loads(entries[0]['data'])
    assert envelope['command'] == 'ping'
    assert envelope['args'] == ['--target', 'e2e']
    assert envelope['target'] == 'all'


def test_cli_cluster_ping_usa_comando_de_protocolo(monkeypatch):
    fake = FakeRedis()
    app = make_cluster_app(fake)
    run_cli(app, monkeypatch, ['logos', 'cluster', 'ping', '--target', 'tag:web', '--timeout', '0.1'])
    keys = app.get('cluster.keys')
    messages = fake.xread({keys.commands_stream(): '0-0'}) or []
    entries = [e for _s, msgs in messages for _i, e in msgs]
    envelope = json.loads(entries[0]['data'])
    assert envelope['command'] == '__ping__'
    assert envelope['target'] == 'tag:web'


def test_cli_agent_once_consome_comando_pendente(monkeypatch):
    fake = FakeRedis()
    app = make_cluster_app(fake)
    transport = app.get('cluster.transport')
    keys = app.get('cluster.keys')
    transport.publish_command({
        'id': 'c-cli', 'command': 'ping', 'args': ['--target', 'cli'], 'target': 'all',
        'sender': 'outro', 'token': '', 'ts': 0.0,
    })
    run_cli(app, monkeypatch, ['logos', 'agent', '--once'])
    messages = fake.xread({keys.results_stream('c-cli'): '0-0'}) or []
    entries = [e for _s, msgs in messages for _i, e in msgs]
    assert len(entries) == 1
    assert json.loads(entries[0]['data'])['output'].strip() == 'ping:cli'


def test_cli_hello_continua_funcionando(capsys, monkeypatch):
    from example import ExampleModule
    from logos_cli import CLIModule
    from logos_cdi.application import Application
    app = Application(modules=[CLIModule(), ExampleModule()])
    run_cli(app, monkeypatch, ['logos', 'hello', '--name', 'Cluster'])
    assert capsys.readouterr().out.strip() == 'Hello, Cluster'
