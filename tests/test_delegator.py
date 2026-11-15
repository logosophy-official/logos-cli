import sys
from argparse import ArgumentParser

from logos_cli.abstract import AbstractCommand
from logos_cli.delegator import DelegatorCommand


class StubCommand(AbstractCommand):

    def __init__(self, result):
        self.result = result
        self.parser = None

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        self.parser = argument_parser
        super().define_arguments(argument_parser)

    def execute(self):
        return self.result


def make_delegator(commands):
    return DelegatorCommand(ArgumentParser(), commands)


def test_init_stores_commands_and_parser():
    commands = {'a': StubCommand('A'), 'b': StubCommand('B')}
    delegator = make_delegator(commands)
    assert delegator.commands is commands
    assert delegator._parser is not None


def test_define_arguments_creates_subparser_per_command():
    commands = {'alpha': StubCommand('A'), 'beta': StubCommand('B')}
    delegator = make_delegator(commands)
    for name, command in commands.items():
        assert command.parser is not None


def test_execute_delegates_to_selected_command(monkeypatch):
    commands = {'alpha': StubCommand('result-alpha'), 'beta': StubCommand('result-beta')}
    delegator = make_delegator(commands)
    monkeypatch.setattr(sys, 'argv', ['logos', 'beta'])
    assert delegator.execute() == 'result-beta'


def test_execute_uses_arguments_property(monkeypatch):
    commands = {'only': StubCommand('ok')}
    delegator = make_delegator(commands)
    monkeypatch.setattr(sys, 'argv', ['logos', 'only'])
    assert delegator.arguments.command == 'only'
    assert delegator.execute() == 'ok'


def test_empty_commands_mapping():
    delegator = make_delegator({})
    assert delegator.commands == {}
