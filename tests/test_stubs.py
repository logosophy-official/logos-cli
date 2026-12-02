from json import loads

from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule, Application
from logos_cdi.container import Container
from logos_cdi.references import Group, Reference
from logos_cdi.resources import Parameter

from logos_cli import CLIModule
from logos_cli.stubs import DumpTypesCommand, GenerateStubsCommand, StubGenerator

from example import ExampleModule


def make_app():
    return Application(modules=[CLIModule(), ExampleModule()])


def test_dev_commands_are_registered():
    delegator = make_app().get('cli.command')
    assert 'dev:types:stub' in delegator.commands
    assert isinstance(delegator.commands['dev:types:stub'], GenerateStubsCommand)
    assert 'dev:types:dump' in delegator.commands
    assert isinstance(delegator.commands['dev:types:dump'], DumpTypesCommand)


def test_inference_resolves_service_classes_and_references():
    types = StubGenerator(make_app()).types()
    assert types['cli.command:hello'] == 'HelloCommand'
    assert types['cli.command'] == 'DelegatorCommand'
    assert types['cli.argument_parser'] == 'ArgumentParser'
    assert types['application'] == 'Application'
    assert types['context'] == 'AbstractContext'


def test_inference_of_parameters_and_groups():
    class ParameterModule(AbstractModule):

        def define_context(self, context: AbstractContext) -> AbstractContext:
            return context.nested(Container({
                'db.host': Parameter('localhost'),
                'db.port': Parameter(5432),
                'db.group': Group(r'^db\.(?P<name>.*)'),
            }))

    app = Application(modules=[ParameterModule()])
    types = StubGenerator(app).types()
    assert types['db.host'] == 'str'
    assert types['db.port'] == 'int'
    assert types['db.group'] == 'Mapping[str, Any]'
    assert types['application'] == 'Application'


def test_inference_breaks_circular_references():
    class CircularModule(AbstractModule):

        def define_context(self, context: AbstractContext) -> AbstractContext:
            return context.nested(Container({
                'left': Parameter(Reference('right')),
                'right': Parameter(Reference('left')),
            }))

    types = StubGenerator(Application(modules=[CircularModule()])).types()
    assert types['left'] == 'Any'
    assert types['right'] == 'Any'


def test_execute_writes_stub_file(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    make_app().get('cli.command:dev:types:stub').execute()
    content = (tmp_path / 'typed_resources.py').read_text(encoding='utf-8')
    compile(content, 'typed_resources.py', 'exec')
    assert "def typed_get(application: Application, name: 'cli.command:hello')" in content
    assert '-> HelloCommand: ...' in content
    assert 'from example import HelloCommand' in content
    assert 'stubs:' in capsys.readouterr().out


def test_execute_accepts_custom_output(tmp_path, monkeypatch):
    import sys
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, 'argv', ['logos', 'dev:types:stub', '--output', 'custom.py'])
    make_app().get('cli.command:dev:types:stub').execute()
    assert (tmp_path / 'custom.py').is_file()


def test_dump_prints_json_to_stdout(capsys):
    make_app().get('cli.command:dev:types:dump').execute()
    dumped = loads(capsys.readouterr().out)
    assert dumped['resources']['cli.command:hello'] == 'HelloCommand'
    assert dumped['resources']['application'] == 'Application'


def test_dump_accepts_output_file(tmp_path, capsys, monkeypatch):
    import sys
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, 'argv', ['logos', 'dev:types:dump', '--output', 'types.json'])
    make_app().get('cli.command:dev:types:dump').execute()
    dumped = loads((tmp_path / 'types.json').read_text(encoding='utf-8'))
    assert dumped['resources']['cli.command:hello'] == 'HelloCommand'
    assert 'stubs:' in capsys.readouterr().out
