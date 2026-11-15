import sys
from argparse import ArgumentParser

import pytest

from logos_cli.abstract import AbstractCommand


class DummyCommand(AbstractCommand):

    def execute(self):
        return 'dummy'


def test_abstract_command_cannot_be_instantiated():
    with pytest.raises(TypeError):
        AbstractCommand()


def test_define_arguments_stores_parser():
    command = DummyCommand()
    parser = ArgumentParser()
    command.define_arguments(parser)
    assert command._parser is parser


def test_arguments_parses_sys_argv(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['logos', 'hello', '--name', 'Elielton'])
    command = DummyCommand()
    parser = ArgumentParser()
    parser.add_argument('--name', default='Anonymous')
    command.define_arguments(parser)
    assert command.arguments.name == 'Elielton'


def test_arguments_default_parser_when_undefined(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['logos'])
    command = DummyCommand()
    namespace = command.arguments
    assert namespace is not None


def test_execute_returns_value():
    command = DummyCommand()
    assert command.execute() == 'dummy'
