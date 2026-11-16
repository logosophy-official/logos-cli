import json
import sys

from logos_cli.cluster.envelope import CommandEnvelope
from logos_cli.cluster.protocol import SPAWN_COMMAND, STOP_COMMAND
from logos_cli.daemon.worker import DaemonWorker
from cluster_app import make_cluster_app
from fake_redis import FakeRedis


def build(fake, **cluster_kwargs):
    from logos_cdi.application import Application
    from logos_cli import CLIModule
    from logos_cli.cluster import ClusterModule
    from logos_cli.daemon import DaemonModule
    from fake_app import FakeModule
    from cluster_app import FakeRedisModule
    return Application(modules=[
        CLIModule(), FakeModule(), ClusterModule(**(cluster_kwargs or {})), DaemonModule(), FakeRedisModule(fake),
    ])


def read_results(fake, keys, command_id):
    messages = fake.xread({keys.results_stream(command_id): '0-0'}) or []
    results = []
    for _stream, entries in messages:
        for _msg_id, fields in entries:
            results.append(json.loads(fields['data']))
    return results


def test_dispatcher_usa_spawn_handler():
    fake = FakeRedis()
    app = build(fake, node_id='n1')
    dispatcher = app.get('cluster.dispatcher')
    keys = app.get('cluster.keys')
    # troca o spawner real por um fake para não subir processo
    spawner = type('S', (), {'spawn': lambda self, name, cmd: 555})()
    dispatcher._handlers[SPAWN_COMMAND] = type('H', (), {'__call__': lambda self, env: __import__('logos_cli.daemon.handlers', fromlist=['SpawnHandler']).SpawnHandler(app.get('cluster.node'), app.get('daemon.registry'), spawner)(env)})()
    spec = {'name': 'w1', 'command': ['echo', 'hi'], 'target': 'all', 'max_restarts': 0}
    assert dispatcher.dispatch({'id': 'sp1', 'command': SPAWN_COMMAND, 'args': [spec], 'target': 'all'}) is True
    results = read_results(fake, keys, 'sp1')
    assert results[0]['ok'] is True
    assert results[0]['pid'] == 555
    assert app.get('daemon.registry').get('w1')['status'] == 'running'


def test_worker_bombeia_logs_e_atualiza_status():
    fake = FakeRedis()
    app = build(fake, node_id='n1')
    keys = app.get('cluster.keys')
    transport = app.get('cluster.transport')
    registry = app.get('daemon.registry')
    registry.save('w2', {'name': 'w2', 'status': 'running', 'pid': 1, 'node': 'n1', 'command': ['echo', 'hello-daemon']})
    worker = DaemonWorker('w2', ['echo', 'hello-daemon'], transport, keys, registry, hb_ttl=15, hb_interval=60)
    code = worker.run()
    assert code == 0
    logs = transport.read_logs('w2')
    lines = [fields['line'] for _m, fields in logs]
    assert 'hello-daemon' in lines
    assert registry.get('w2')['status'] in ('finished', 'exited')


def test_cli_daemon_start_publica_spawn_e_salva_pending(monkeypatch, capsys):
    fake = FakeRedis()
    app = build(fake, node_id='n1')
    keys = app.get('cluster.keys')
    monkeypatch.setattr(sys, 'argv', ['logos', 'daemon', 'start', '--name', 'api', '--target', 'all', '--restart', '2', '--', 'sleep', '30'])
    app.get('cli.command').execute()
    # salvou pending no registry
    saved = app.get('daemon.registry').get('api')
    assert saved['status'] == 'pending'
    assert saved['command'] == ['sleep', '30']
    assert saved['max_restarts'] == 2
    # publicó envelope de spawn na fila
    messages = fake.xread({keys.commands_stream(): '0-0'}) or []
    entries = [e for _s, msgs in messages for _i, e in msgs]
    assert len(entries) == 1
    envelope = json.loads(entries[0]['data'])
    assert envelope['command'] == SPAWN_COMMAND
    assert envelope['args'][0]['name'] == 'api'
    out = capsys.readouterr().out
    assert 'api' in out


def test_cli_daemon_list_mostra_status(capsys, monkeypatch):
    fake = FakeRedis()
    app = build(fake, node_id='n1')
    registry = app.get('daemon.registry')
    registry.save('api', {'name': 'api', 'status': 'running', 'node': 'n1', 'pid': 10, 'restarts': 1})
    keys = app.get('cluster.keys')
    app.get('cluster.transport').set_key(keys.daemon_hb('api'), '1', 15)
    monkeypatch.setattr(sys, 'argv', ['logos', 'daemon', 'list'])
    app.get('cli.command').execute()
    out = capsys.readouterr().out
    assert 'api' in out and 'running' in out and 'n1' in out


def test_cli_daemon_list_mostra_stale_sem_hb(capsys, monkeypatch):
    fake = FakeRedis()
    app = build(fake, node_id='n1')
    app.get('daemon.registry').save('api', {'name': 'api', 'status': 'running', 'node': 'n1', 'pid': 10})
    monkeypatch.setattr(sys, 'argv', ['logos', 'daemon', 'list'])
    app.get('cli.command').execute()
    assert 'stale' in capsys.readouterr().out


def test_cli_daemon_logs_imprime_linhas(capsys, monkeypatch):
    fake = FakeRedis()
    app = build(fake, node_id='n1')
    transport = app.get('cluster.transport')
    transport.add_log('api', 'linha1')
    transport.add_log('api', 'linha2')
    monkeypatch.setattr(sys, 'argv', ['logos', 'daemon', 'logs', 'api'])
    app.get('cli.command').execute()
    out = capsys.readouterr().out.strip().splitlines()
    assert out == ['linha1', 'linha2']


def test_cli_daemon_stop_publica_stop_no_node_dono(monkeypatch):
    fake = FakeRedis()
    app = build(fake, node_id='n1')
    app.get('daemon.registry').save('api', {'name': 'api', 'status': 'running', 'node': 'n2', 'pid': 10})
    keys = app.get('cluster.keys')
    monkeypatch.setattr(sys, 'argv', ['logos', 'daemon', 'stop', 'api'])
    app.get('cli.command').execute()
    messages = fake.xread({keys.commands_stream(): '0-0'}) or []
    entries = [e for _s, msgs in messages for _i, e in msgs]
    assert len(entries) == 1
    envelope = json.loads(entries[0]['data'])
    assert envelope['command'] == STOP_COMMAND
    assert envelope['target'] == 'node:n2'
    assert envelope['args'] == [{'name': 'api'}]


def test_cli_daemon_delete_remove_do_registro(monkeypatch, capsys):
    fake = FakeRedis()
    app = build(fake, node_id='n1')
    app.get('daemon.registry').save('api', {'name': 'api', 'status': 'stopped', 'node': 'n1'})
    monkeypatch.setattr(sys, 'argv', ['logos', 'daemon', 'delete', 'api'])
    app.get('cli.command').execute()
    assert app.get('daemon.registry').get('api') is None
    assert 'deleted' in capsys.readouterr().out


def test_agent_run_once_chama_babysit():
    fake = FakeRedis()
    app = build(fake, node_id='n1')
    registry = app.get('daemon.registry')
    registry.save('api', {'name': 'api', 'node': 'n1', 'status': 'running', 'command': ['sleep', '5'], 'max_restarts': 0})
    agent = app.get('cluster.agent')
    agent.run_once()
    # sem heartbeat e max_restarts=0 → babysit marca dead
    assert registry.get('api')['status'] == 'dead'
