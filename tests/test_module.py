from argparse import ArgumentParser

from logos_cdi.application import Application

from logos_cli import CLIModule
from logos_cli.delegator import DelegatorCommand


def make_app(modules=None):
    return Application(modules=modules or [CLIModule()])


def test_module_registers_cli_resources():
    app = make_app()
    assert app.has('cli.argument_parser')
    assert app.has('cli.command_delegator.class')
    assert app.has('cli.command')


def test_argument_parser_is_argument_parser_instance():
    app = make_app()
    assert isinstance(app.get('cli.argument_parser'), ArgumentParser)


def test_cli_command_is_delegator_command():
    app = make_app()
    assert isinstance(app.get('cli.command'), DelegatorCommand)


def test_delegator_has_only_builtin_collect_skills_command_without_command_resources():
    app = make_app()
    delegator = app.get('cli.command')
    assert set(delegator.commands.keys()) == {'collect:skills', 'dev:types:stub', 'dev:types:dump'}


def test_group_discovers_registered_commands():
    from fake_app import FakeModule

    app = make_app(modules=[CLIModule(), FakeModule()])
    delegator = app.get('cli.command')
    assert set(delegator.commands.keys()) == {'ping', 'collect:skills', 'dev:types:stub', 'dev:types:dump'}
    assert 'ping' in delegator.commands
