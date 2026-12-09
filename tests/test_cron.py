import sys
from argparse import ArgumentParser
from datetime import datetime, timedelta

import pytest

from logos_cli.cron.abstract import AbstractCronExecutor
from logos_cli.cron.command import CronExecutorCommand, CronRegisterCommand, CronStatusCommand
from logos_cli.cron.cron import Cron
from logos_cli.cron.error import CronError
from logos_cli.cron.parser import parse
from logos_cli.cron.repository import SQLiteCronRepository

PAST = datetime(2020, 1, 1).isoformat()


class OkExecutor(AbstractCronExecutor):

    def validate(self, configuration):
        return True

    def execute(self, configuration):
        return {'ran': True}


class FailExecutor(AbstractCronExecutor):

    def validate(self, configuration):
        return True

    def execute(self, configuration):
        raise RuntimeError('boom')


class InvalidExecutor(AbstractCronExecutor):

    def validate(self, configuration):
        return {'field': ['obrigatório']}

    def execute(self, configuration):
        return {}


def make_repository(tmp_path, **kwargs) -> SQLiteCronRepository:
    return SQLiteCronRepository(str(tmp_path / 'crons.sqlite'), Cron(), **kwargs)


def due(repository, name, status='waiting'):
    with repository._write() as conn:
        conn.execute('UPDATE cron SET next_execution = ?, status = ? WHERE name = ?', (PAST, status, name))


def row(repository, name):
    with repository._write() as conn:
        return conn.execute('SELECT next_execution, status FROM cron WHERE name = ?', (name,)).fetchone()


def run(command, argv, monkeypatch):
    parser = ArgumentParser()
    command.define_arguments(parser)
    monkeypatch.setattr(sys, 'argv', ['logos'] + argv)
    command.execute()


def test_parse_expands_fields():
    fields = parse('*/15 * 1 JAN *')
    assert fields['minute'] == {0, 15, 30, 45}
    assert fields['day'] == {1}
    assert fields['month'] == {1}
    assert fields['day_star'] is False
    assert fields['weekday_star'] is True


def test_parse_weekday_names_and_seven_as_sunday():
    fields = parse('0 0 * * SUN')
    assert fields['weekday'] == {0}
    fields = parse('0 0 * * 7')
    assert fields['weekday'] == {0}


def test_parse_errors():
    for notation in ['* * * *', '60 * * * *', '0 0 * * SEG', '0 5-1 * * *', '0/0 * * * *']:
        with pytest.raises(CronError):
            parse(notation)


def test_next_skips_to_next_window():
    cron = Cron()
    assert cron.next('*/15 * * * *', datetime(2025, 1, 15, 10, 30)) == datetime(2025, 1, 15, 10, 45)
    assert cron.next('0 9 * * MON', datetime(2025, 1, 18, 12, 0)) == datetime(2025, 1, 20, 9, 0)
    assert cron.next('0 0 31 1 *', datetime(2025, 1, 1)) == datetime(2025, 1, 31)


def test_next_impossible_notation_raises():
    with pytest.raises(CronError):
        Cron().next('0 0 31 2 *', datetime(2025, 1, 1))


def test_register_and_claim_once(tmp_path):
    repository = make_repository(tmp_path)
    repository.create_or_update('backup', notation='0 5 * * *', cron_type='ok', configuration={})
    due(repository, 'backup')
    claimed = repository.find_to_process({}, 10)
    assert len(claimed) == 1
    assert claimed[0]['status'] == 'processing'
    assert repository.find_to_process({}, 10) == []


def test_errored_cron_is_retried_when_due(tmp_path):
    repository = make_repository(tmp_path)
    repository.create_or_update('backup', notation='0 5 * * *', cron_type='ok', configuration={})
    due(repository, 'backup', status='errored')
    claimed = repository.find_to_process({}, 10)
    assert [c['name'] for c in claimed] == ['backup']


def test_stuck_processing_is_reclaimed_after_timeout(tmp_path):
    repository = make_repository(tmp_path, processing_timeout=timedelta(minutes=30))
    repository.create_or_update('backup', notation='0 5 * * *', cron_type='ok', configuration={})
    due(repository, 'backup')
    repository.find_to_process({}, 10)
    assert repository.find_to_process({}, 10) == []
    with repository._write() as conn:
        conn.execute("UPDATE cron SET claimed_at = ? WHERE name = 'backup'", ((datetime.now() - timedelta(minutes=31)).isoformat(),))
    claimed = repository.find_to_process({}, 10)
    assert [c['name'] for c in claimed] == ['backup']


def test_stop_preserves_next_execution_and_reactivate_recomputes(tmp_path):
    repository = make_repository(tmp_path)
    cron = Cron()
    repository.create_or_update('backup', notation='0 5 1 * *', cron_type='ok', configuration={})
    before = row(repository, 'backup')[0]
    repository.create_or_update('backup', status='stopped')
    assert row(repository, 'backup') == (before, 'stopped')
    repository.create_or_update('backup', status='waiting')
    next_execution, status = row(repository, 'backup')
    assert status == 'waiting'
    assert next_execution == cron.next('0 5 1 * *').isoformat()


def test_create_or_update_unknown_name_raises(tmp_path):
    repository = make_repository(tmp_path)
    with pytest.raises(ValueError):
        repository.create_or_update('nao_existe', status='stopped')


def test_find_to_process_rejects_unknown_filters(tmp_path):
    repository = make_repository(tmp_path)
    with pytest.raises(ValueError):
        repository.find_to_process({'foo': 'bar'})


def test_executor_success_reschedules_to_waiting(tmp_path, monkeypatch, capsys):
    repository = make_repository(tmp_path)
    repository.create_or_update('backup', notation='0 5 * * *', cron_type='ok', configuration={})
    due(repository, 'backup')
    command = CronExecutorCommand(repository, {'ok': OkExecutor()})
    run(command, ['cron:executor'], monkeypatch)
    next_execution, status = row(repository, 'backup')
    assert status == 'waiting'
    assert datetime.fromisoformat(next_execution) > datetime.now()
    assert '1 cron(s) executados, 0 com erro' in capsys.readouterr().out


def test_executor_failure_marks_errored_and_keeps_cron_alive(tmp_path, monkeypatch, capsys):
    repository = make_repository(tmp_path)
    repository.create_or_update('backup', notation='0 5 * * *', cron_type='fail', configuration={})
    due(repository, 'backup')
    command = CronExecutorCommand(repository, {'fail': FailExecutor()})
    with pytest.raises(SystemExit):
        run(command, ['cron:executor'], monkeypatch)
    next_execution, status = row(repository, 'backup')
    assert status == 'errored'
    assert datetime.fromisoformat(next_execution) > datetime.now()
    out = capsys.readouterr().out
    assert 'backup' in out and 'boom' in out


def test_register_persists_cron(tmp_path, monkeypatch):
    repository = make_repository(tmp_path)
    command = CronRegisterCommand(repository, {'ok': OkExecutor()})
    run(command, ['cron:register', '--name', 'backup', '--type', 'ok', '--notation', '0 5 * * *', '--configuration', '{}'], monkeypatch)
    next_execution, status = row(repository, 'backup')
    assert status == 'waiting'
    assert next_execution == Cron().next('0 5 * * *').isoformat()


def test_register_invalid_configuration_exits_nonzero(tmp_path, monkeypatch, capsys):
    repository = make_repository(tmp_path)
    command = CronRegisterCommand(repository, {'invalid': InvalidExecutor()})
    with pytest.raises(SystemExit):
        run(command, ['cron:register', '--name', 'x', '--type', 'invalid', '--notation', '0 5 * * *', '--configuration', '{}'], monkeypatch)
    with repository._write() as conn:
        assert conn.execute('SELECT COUNT(*) FROM cron').fetchone()[0] == 0
    assert 'obrigatório' in capsys.readouterr().out


def test_status_command_stops_cron(tmp_path, monkeypatch):
    repository = make_repository(tmp_path)
    repository.create_or_update('backup', notation='0 5 * * *', cron_type='ok', configuration={})
    due(repository, 'backup')
    command = CronStatusCommand(repository, 'stopped')
    run(command, ['cron:stop', '--name', 'backup'], monkeypatch)
    assert row(repository, 'backup')[1] == 'stopped'
    assert repository.find_to_process({}, 10) == []
