import json
import sys

import pytest

from logos_cdi.application import Application
from logos_cli import CLIModule
from logos_cli.cluster import ClusterModule
from logos_cli.daemon import DaemonModule
from logos_cli.schedule import ScheduleModule
from logos_cli.schedule.cron import CronSchedule
from logos_cli.schedule.job import ScheduleJob
from logos_cli.schedule.lock import JobLock
from logos_cli.schedule.scheduler import Scheduler
from cluster_app import FakeRedisModule
from fake_app import FakeModule
from fake_redis import FakeRedis


def build(fake, runner=None, **cluster_kwargs):
    from logos_cdi.abstract import AbstractContext
    from logos_cdi.application import AbstractModule
    from logos_cdi.container import Container
    from logos_cdi.resources import Parameter

    class RunnerOverride(AbstractModule):
        def define_context(self, context: AbstractContext) -> AbstractContext:
            return context.nested(Container({'cluster.runner': Parameter(runner)}))

    modules = [
        CLIModule(), FakeModule(), ClusterModule(**(cluster_kwargs or {})),
        DaemonModule(), ScheduleModule(), FakeRedisModule(fake),
    ]
    if runner is not None:
        modules.append(RunnerOverride())
    return Application(modules=modules)


class FakeExecutor:
    def __init__(self, result=None):
        self.calls = []
        self._result = result or {'ok': True, 'output': 'ping:x\n'}

    def execute(self, command, args):
        self.calls.append({'command': command, 'args': list(args)})
        return self._result


class FakeRunner:
    def __init__(self, results=None):
        self.calls = []
        self._results = results if results is not None else [{'ok': True, 'node': 'n1'}]

    def run(self, command, args, target='all', timeout=10.0):
        self.calls.append({'command': command, 'args': list(args), 'target': target, 'timeout': timeout})
        return self._results

    @staticmethod
    def print_results(results):
        for r in results:
            print(r.get('node'), r.get('ok'))


def test_job_roundtrip():
    job = ScheduleJob(name='j1', cron='*/5 * * * *', command='ping', args=['--target', 'x'],
                      target='tag:web', next_run=123.0, last_run=100.0, last_result='ok')
    assert ScheduleJob.from_dict(json.loads(json.dumps(job.to_dict()))) == job


def test_cron_valida_e_calcula_proxima_execucao():
    from time import time
    now = time()
    cron = CronSchedule('*/5 * * * *')
    assert cron.next_after(now) > now
    assert 0 < CronSchedule('* * * * *').next_after(now) - now <= 60.0


def test_cron_invalida_levanta_erro():
    with pytest.raises(ValueError):
        CronSchedule('nao-e-cron')


def test_lock_try_e_release():
    fake = FakeRedis()
    app = build(fake)
    lock = JobLock(app.get('cluster.transport'), app.get('cluster.keys'), ttl=60)
    assert lock.try_lock('j1') is True
    assert lock.try_lock('j1') is False
    lock.release('j1')
    assert lock.try_lock('j1') is True


def test_scheduler_executa_job_devido_localmente():
    fake = FakeRedis()
    app = build(fake, node_id='n1')
    registry = app.get('schedule.registry')
    registry.save('j1', ScheduleJob(name='j1', cron='* * * * *', command='ping',
                                    args=['--target', 'x'], target='any', next_run=1.0).to_dict())
    executor = FakeExecutor()
    scheduler = Scheduler(registry, app.get('schedule.lock'), app.get('cluster.matcher'), executor)
    actions = scheduler.tick()
    assert actions == [{'job': 'j1', 'result': 'ok: ping:x'}]
    assert executor.calls[0]['command'] == 'ping'
    assert executor.calls[0]['args'] == ['--target', 'x']
    saved = registry.get('j1')
    assert saved['last_result'] == 'ok: ping:x'
    assert saved['last_run'] is not None
    assert saved['next_run'] > 1.0  # recalculado pro futuro
    keys = app.get('cluster.keys')
    assert fake.get(keys.lock_job('j1')) is None  # lock liberado


def test_scheduler_ignora_desabilitado_futuro_e_de_outro_target():
    fake = FakeRedis()
    app = build(fake, node_id='n1', tags='web')
    registry = app.get('schedule.registry')
    registry.save('off', ScheduleJob(name='off', cron='* * * * *', command='ping', enabled=False, next_run=1.0).to_dict())
    registry.save('futuro', ScheduleJob(name='futuro', cron='* * * * *', command='ping', next_run=9e9).to_dict())
    registry.save('outro', ScheduleJob(name='outro', cron='* * * * *', command='ping', target='node:n2', next_run=1.0).to_dict())
    executor = FakeExecutor()
    scheduler = Scheduler(registry, app.get('schedule.lock'), app.get('cluster.matcher'), executor)
    assert scheduler.tick() == []
    assert executor.calls == []


def test_scheduler_nao_executa_sem_lock():
    fake = FakeRedis()
    app = build(fake, node_id='n1')
    registry = app.get('schedule.registry')
    registry.save('j1', ScheduleJob(name='j1', cron='* * * * *', command='ping', next_run=1.0).to_dict())
    lock = app.get('schedule.lock')
    assert lock.try_lock('j1') is True  # outro node segurou o lock
    executor = FakeExecutor()
    assert Scheduler(registry, lock, app.get('cluster.matcher'), executor).tick() == []
    assert executor.calls == []


def test_registry_schedule_usa_hash_correto():
    fake = FakeRedis()
    app = build(fake)
    registry = app.get('schedule.registry')
    registry.save('j1', {'name': 'j1'})
    keys = app.get('cluster.keys')
    assert fake.hget(keys.schedule_hash(), 'j1') is not None
    registry.delete('j1')
    assert registry.get('j1') is None


def run_cli(app, monkeypatch, argv):
    monkeypatch.setattr(sys, 'argv', argv)
    return app.get('cli.command').execute()


def test_cli_add_salva_job_com_next_run(monkeypatch, capsys):
    fake = FakeRedis()
    app = build(fake)
    run_cli(app, monkeypatch, ['logos', 'schedule', 'add', '*/5 * * * *',
                               '--name', 'meu-job', '--target', 'tag:web', '--', 'ping', '--target', 'x'])
    job = app.get('schedule.registry').get('meu-job')
    assert job['cron'] == '*/5 * * * *'
    assert job['command'] == 'ping'
    assert job['args'] == ['--target', 'x']
    assert job['target'] == 'tag:web'
    assert job['enabled'] is True
    assert job['next_run'] > 0
    assert 'added' in capsys.readouterr().out


def test_cli_add_rejeita_cron_invalido(monkeypatch, capsys):
    fake = FakeRedis()
    app = build(fake)
    run_cli(app, monkeypatch, ['logos', 'schedule', 'add', 'xxx', 'ping', '--name', 'bad'])
    assert 'inválida' in capsys.readouterr().out
    assert app.get('schedule.registry').all() == {}


def test_cli_list_remove_enable_disable(monkeypatch, capsys):
    fake = FakeRedis()
    app = build(fake)
    registry = app.get('schedule.registry')
    registry.save('j1', ScheduleJob(name='j1', cron='* * * * *', command='ping', next_run=9e9).to_dict())
    run_cli(app, monkeypatch, ['logos', 'schedule', 'list'])
    assert 'j1' in capsys.readouterr().out
    run_cli(app, monkeypatch, ['logos', 'schedule', 'disable', 'j1'])
    assert registry.get('j1')['enabled'] is False
    run_cli(app, monkeypatch, ['logos', 'schedule', 'enable', 'j1'])
    assert registry.get('j1')['enabled'] is True
    run_cli(app, monkeypatch, ['logos', 'schedule', 'remove', 'j1'])
    assert registry.get('j1') is None


def test_cli_run_dispara_remoto(monkeypatch, capsys):
    fake = FakeRedis()
    runner = FakeRunner()
    app = build(fake, runner=runner)
    registry = app.get('schedule.registry')
    registry.save('j1', ScheduleJob(name='j1', cron='0 0 1 1 *', command='ping', args=['--target', 'agora'],
                                    target='node:n9', next_run=9e9).to_dict())
    run_cli(app, monkeypatch, ['logos', 'schedule', 'run', 'j1'])
    assert runner.calls[0]['command'] == 'ping'
    assert runner.calls[0]['args'] == ['--target', 'agora']
    assert runner.calls[0]['target'] == 'node:n9'
    assert registry.get('j1')['last_run'] is not None


def test_agent_tick_executa_job_local(monkeypatch):
    fake = FakeRedis()
    app = build(fake, node_id='n1')
    registry = app.get('schedule.registry')
    registry.save('j1', ScheduleJob(name='j1', cron='* * * * *', command='ping', args=['--target', 'tick'],
                                    target='any', next_run=1.0).to_dict())
    app.get('cluster.agent').run_once()
    saved = registry.get('j1')
    assert saved['next_run'] > 1.0
    assert saved['last_result'].startswith('ok: ping:tick')
