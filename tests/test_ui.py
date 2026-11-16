from time import time

from logos_cli.ui import Ui


def test_table_renderiza_conteudo(capsys):
    Ui().table(['NODE', 'STATUS'], [('n1', 'running'), ('n2', 'stopped')], title='daemons')
    out = capsys.readouterr().out
    assert 'NODE' in out and 'n1' in out and 'running' in out and 'n2' in out and 'daemons' in out


def test_ok_err_info(capsys):
    ui = Ui()
    ui.ok('algo certo')
    ui.err('algo errado')
    ui.info('só info')
    out = capsys.readouterr().out
    assert 'algo certo' in out
    assert 'algo errado' in out
    assert 'só info' in out


def test_fmt_age():
    ui = Ui()
    assert ui.fmt_age(None) == '-'
    assert ui.fmt_age(time()) == '0s'
    assert ui.fmt_age(time() - 130) == '2m'
    assert ui.fmt_age(time() - 7200) == '2h'


def test_fmt_ts():
    ui = Ui()
    assert ui.fmt_ts(None) == '-'
    assert len(ui.fmt_ts(time())) == 19


def test_args_splitter():
    from logos_cli.argsplit import ArgsSplitter
    splitter = ArgsSplitter({'--target': str, '--timeout': float})
    values, remaining = splitter.split(['--timeout', '0.2', '--', '--target', 'e2e'])
    assert values == {'timeout': 0.2}
    assert remaining == ['--target', 'e2e']
    values, remaining = splitter.split(['hello', '--target=node:n1', 'x'])
    assert values == {'target': 'node:n1'}
    assert remaining == ['hello', 'x']
