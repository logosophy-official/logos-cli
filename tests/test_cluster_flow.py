import json

from logos_cli.cluster.protocol import PING_COMMAND
from cluster_app import make_cluster_app
from fake_redis import FakeRedis


def envelope_dict(command='ping', args=None, target='all', token='', command_id='cmd1'):
    return {
        'id': command_id,
        'command': command,
        'args': args or [],
        'target': target,
        'sender': 'other-node',
        'token': token,
        'ts': 0.0,
    }


def read_results(fake, keys, command_id):
    messages = fake.xread({keys.results_stream(command_id): '0-0'}) or []
    results = []
    for _stream, entries in messages:
        for _msg_id, fields in entries:
            results.append(json.loads(fields['data']))
    return results


def test_executor_executa_comando_local_e_captura_output():
    app = make_cluster_app(FakeRedis())
    executor = app.get('cluster.executor')
    result = executor.execute('ping', ['--target', 'abc'])
    assert result['ok'] is True
    assert result['output'].strip() == 'ping:abc'


def test_executor_comando_invalido_retorna_erro():
    app = make_cluster_app(FakeRedis())
    executor = app.get('cluster.executor')
    result = executor.execute('nao_existe', [])
    assert result['ok'] is False
    assert 'error' in result


def test_dispatcher_executa_e_publica_resultado():
    fake = FakeRedis()
    app = make_cluster_app(fake)
    dispatcher = app.get('cluster.dispatcher')
    keys = app.get('cluster.keys')
    assert dispatcher.dispatch(envelope_dict(args=['--target', 'remoto'])) is True
    results = read_results(fake, keys, 'cmd1')
    assert len(results) == 1
    assert results[0]['ok'] is True
    assert results[0]['output'].strip() == 'ping:remoto'
    assert results[0]['node'] == app.get('cluster.node').id


def test_dispatcher_ignora_target_de_outro_node():
    fake = FakeRedis()
    app = make_cluster_app(fake)
    dispatcher = app.get('cluster.dispatcher')
    keys = app.get('cluster.keys')
    assert dispatcher.dispatch(envelope_dict(target='node:outro')) is False
    assert read_results(fake, keys, 'cmd1') == []


def test_dispatcher_rejeita_token_invalido():
    fake = FakeRedis()
    app = make_cluster_app(fake, cluster_kwargs={'token': 'secret'})
    dispatcher = app.get('cluster.dispatcher')
    keys = app.get('cluster.keys')
    assert dispatcher.dispatch(envelope_dict(token='errado')) is False
    assert dispatcher.dispatch(envelope_dict(token='secret')) is True
    assert len(read_results(fake, keys, 'cmd1')) == 1


def test_dispatcher_target_any_so_um_claim():
    fake = FakeRedis()
    app = make_cluster_app(fake)
    dispatcher = app.get('cluster.dispatcher')
    keys = app.get('cluster.keys')
    assert dispatcher.dispatch(envelope_dict(target='any', command_id='c-any')) is True
    assert dispatcher.dispatch(envelope_dict(target='any', command_id='c-any')) is False
    assert len(read_results(fake, keys, 'c-any')) == 1


def test_dispatcher_ping_responde_sem_executar_comando():
    fake = FakeRedis()
    app = make_cluster_app(fake)
    dispatcher = app.get('cluster.dispatcher')
    keys = app.get('cluster.keys')
    assert dispatcher.dispatch(envelope_dict(command=PING_COMMAND, command_id='c-ping')) is True
    results = read_results(fake, keys, 'c-ping')
    assert results[0]['pong'] is True


def test_agent_run_once_consome_fila_e_responde():
    fake = FakeRedis()
    app = make_cluster_app(fake)
    transport = app.get('cluster.transport')
    keys = app.get('cluster.keys')
    transport.publish_command(envelope_dict(args=['--target', 'via-agent'], command_id='c-agent'))
    agent = app.get('cluster.agent')
    consumed = agent.run_once()
    assert consumed == 1
    results = read_results(fake, keys, 'c-agent')
    assert len(results) == 1
    assert results[0]['output'].strip() == 'ping:via-agent'
    # heartbeat foi renovado
    assert fake.get(keys.node(agent._node.id)) is not None
    # fila consumida: segundo ciclo não repete
    assert agent.run_once() == 0


def test_runner_publica_envelope_na_fila():
    fake = FakeRedis()
    app = make_cluster_app(fake)
    runner = app.get('cluster.runner')
    keys = app.get('cluster.keys')
    results = runner.run('ping', ['--target', 'x'], target='node:n1', timeout=0.1)
    assert results == []
    messages = fake.xread({keys.commands_stream(): '0-0'}) or []
    entries = [e for _s, msgs in messages for _i, e in msgs]
    assert len(entries) == 1
    envelope = json.loads(entries[0]['data'])
    assert envelope['command'] == 'ping'
    assert envelope['args'] == ['--target', 'x']
    assert envelope['target'] == 'node:n1'
    assert envelope['sender'] == app.get('cluster.node').id


def test_collector_agrega_resultados_publicados():
    fake = FakeRedis()
    app = make_cluster_app(fake)
    transport = app.get('cluster.transport')
    collector = app.get('cluster.collector')
    transport.publish_result('c1', {'node': 'n1', 'ok': True, 'output': 'a'})
    transport.publish_result('c1', {'node': 'n2', 'ok': True, 'output': 'b'})
    results = collector.collect('c1', timeout=0.2)
    assert {r['node'] for r in results} == {'n1', 'n2'}
