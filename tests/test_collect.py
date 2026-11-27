import sys
from pathlib import Path

from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule, Application

from logos_cli import CLIModule
from logos_cli.collect import CollectSkillsCommand
from logos_cli.delegator import DelegatorCommand


def make_app(modules=None):
    return Application(modules=modules or [CLIModule()])


FAKE_MODULE = '''
from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule


class FakeSkillsModule(AbstractModule):

    def define_context(self, context: AbstractContext) -> AbstractContext:
        return context
'''


def run_collect(monkeypatch, tmp_path, *extra, modules=None):
    (tmp_path / 'pyproject.toml').write_text('')
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, 'argv', ['logos', 'collect:skills', *extra])
    make_app(modules).get('cli.command').execute()


def test_collect_skills_command_is_registered():
    app = make_app()
    delegator = app.get('cli.command')
    assert isinstance(delegator, DelegatorCommand)
    assert 'collect:skills' in delegator.commands
    assert isinstance(delegator.commands['collect:skills'], CollectSkillsCommand)


def test_collect_copies_skills_from_logos_cdi(tmp_path, capsys, monkeypatch):
    run_collect(monkeypatch, tmp_path)
    out = capsys.readouterr().out
    target = tmp_path / '.agents' / 'skills'
    logos_cdi_skills = Path(logos_cdi_dir()) / 'skills'
    found = [d for d in logos_cdi_skills.iterdir() if d.is_dir()]
    assert found, 'logos-cdi 0.3.0 deveria empacotar skills'
    for slug_dir in found:
        dest = target / slug_dir.name / 'SKILL.md'
        assert dest.is_file(), slug_dir.name
        assert dest.read_text(encoding='utf-8') == (slug_dir / 'SKILL.md').read_text(encoding='utf-8')
        assert f'logos_cdi:{slug_dir.name}: instalado em' in out


def test_collect_copies_skills_from_project_modules(tmp_path, capsys, monkeypatch):
    (tmp_path / 'fake_mod.py').write_text(FAKE_MODULE)
    skill = tmp_path / 'skills' / 'minha-skill'
    skill.mkdir(parents=True)
    (skill / 'SKILL.md').write_text('# minha skill\n')
    monkeypatch.syspath_prepend(str(tmp_path))
    from fake_mod import FakeSkillsModule

    run_collect(monkeypatch, tmp_path, modules=[CLIModule(), FakeSkillsModule()])
    out = capsys.readouterr().out
    dest = tmp_path / '.agents' / 'skills' / 'minha-skill' / 'SKILL.md'
    assert dest.is_file()
    assert dest.read_text(encoding='utf-8') == '# minha skill\n'
    assert 'minha-skill: instalado em' in out


def test_collect_cron_skill_only_when_cron_module_registered(tmp_path, capsys, monkeypatch):
    from logos_cli.cron import CronModule

    run_collect(monkeypatch, tmp_path)
    capsys.readouterr()
    assert not (tmp_path / '.agents' / 'skills' / 'logos-cli-cron').exists()

    run_collect(monkeypatch, tmp_path, '--force', modules=[CLIModule(), CronModule()])
    out = capsys.readouterr().out
    assert (tmp_path / '.agents' / 'skills' / 'logos-cli-cron' / 'SKILL.md').is_file()
    assert 'cron:logos-cli-cron: instalado em' in out


def test_collect_skips_existing_without_force(tmp_path, capsys, monkeypatch):
    run_collect(monkeypatch, tmp_path)
    capsys.readouterr()
    run_collect(monkeypatch, tmp_path)
    out = capsys.readouterr().out
    assert 'já existe, pulando' in out
    assert 'instalado em' not in out


def test_collect_force_overwrites(tmp_path, capsys, monkeypatch):
    run_collect(monkeypatch, tmp_path)
    capsys.readouterr()
    run_collect(monkeypatch, tmp_path, '--force')
    out = capsys.readouterr().out
    assert 'instalado em' in out
    assert 'já existe, pulando' not in out


def logos_cdi_dir():
    import logos_cdi
    return Path(logos_cdi.__file__).parent
