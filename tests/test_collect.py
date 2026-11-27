import sys
from importlib.resources import files

from logos_cdi.application import Application

from logos_cli import CLIModule
from logos_cli.delegator import DelegatorCommand
from logos_cli.collect import CollectSkillsCommand


def make_app():
    return Application(modules=[CLIModule()])


def expected_skills():
    skills_root = files('logos_cdi') / 'skills'
    return sorted(d.name for d in skills_root.iterdir() if d.is_dir() and (d / 'SKILL.md').is_file())


def run_skills(monkeypatch, tmp_path, *extra):
    (tmp_path / 'pyproject.toml').write_text('')
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, 'argv', ['logos', 'collect:skills', *extra])
    make_app().get('cli.command').execute()


def test_skills_command_is_registered():
    app = make_app()
    delegator = app.get('cli.command')
    assert isinstance(delegator, DelegatorCommand)
    assert 'collect:skills' in delegator.commands
    assert isinstance(delegator.commands['collect:skills'], CollectSkillsCommand)


def test_skills_command_copies_all_packaged_skills(tmp_path, capsys, monkeypatch):
    run_skills(monkeypatch, tmp_path)
    out = capsys.readouterr().out
    target = tmp_path / '.vibe' / 'skills'
    for slug in expected_skills():
        dest = target / slug / 'SKILL.md'
        assert dest.is_file(), slug
        assert dest.read_text(encoding='utf-8') == (files('logos_cdi') / 'skills' / slug / 'SKILL.md').read_text(encoding='utf-8')
        assert f'{slug}: instalado em' in out


def test_skills_command_skips_existing_without_force(tmp_path, capsys, monkeypatch):
    run_skills(monkeypatch, tmp_path)
    capsys.readouterr()
    run_skills(monkeypatch, tmp_path)
    out = capsys.readouterr().out
    assert 'já existe, pulando' in out
    assert 'instalado em' not in out


def test_skills_command_force_overwrites(tmp_path, capsys, monkeypatch):
    run_skills(monkeypatch, tmp_path)
    capsys.readouterr()
    run_skills(monkeypatch, tmp_path, '--force')
    out = capsys.readouterr().out
    assert 'instalado em' in out
    assert 'já existe, pulando' not in out
