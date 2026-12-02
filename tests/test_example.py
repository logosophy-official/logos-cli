import sys

from logos_cdi.application import Application

from example import ExampleModule, HelloCommand
from logos_cli import CLIModule
from logos_cli.delegator import DelegatorCommand


def make_app():
    return Application(modules=[CLIModule(), ExampleModule()])


def test_example_module_registers_hello_command():
    app = make_app()
    delegator = app.get('cli.command')
    assert isinstance(delegator, DelegatorCommand)
    assert set(delegator.commands.keys()) == {'hello', 'collect:skills', 'dev:types:stub', 'dev:types:dump'}
    assert isinstance(delegator.commands['hello'], HelloCommand)


def test_hello_command_default_name(capsys, monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['logos', 'hello'])
    app = make_app()
    app.get('cli.command').execute()
    assert capsys.readouterr().out.strip() == 'Hello, Anonymous'


def test_hello_command_custom_name(capsys, monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['logos', 'hello', '--name', 'Elielton'])
    app = make_app()
    app.get('cli.command').execute()
    assert capsys.readouterr().out.strip() == 'Hello, Elielton'
