from argparse import ArgumentParser
from json import dumps
from pathlib import Path
from typing import Any, Mapping

from logos_cli.abstract import AbstractCommand
from logos_cdi.abstract import AbstractContext, AbstractReference, AbstractResource
from logos_cdi.application import Application
from logos_cdi.references import Class, CurrentContext, Group, Reference
from logos_cdi.resources import Parameter, Service


class StubGenerator:

    builtin_types: Mapping[type, str] = {
        bool: 'bool', bytes: 'bytes', float: 'float', int: 'int', str: 'str', type(None): 'None',
    }

    def __init__(self, application: Application) -> None:
        super().__init__()
        self.application = application
        self.imports: dict = {}

    def collect(self) -> Mapping[str, AbstractResource]:
        resources: dict = {}
        context = self.application._context
        while context is not None:
            for resource_name, resource in context.resources().items():
                resources.setdefault(resource_name, resource)
            context = context.parent()
        resources.setdefault('context', CurrentContext())
        return resources

    def class_type(self, klass: type) -> str:
        if klass.__module__ == 'builtins':
            return klass.__name__
        self.imports.setdefault(klass.__module__, set()).add(klass.__qualname__)
        return klass.__qualname__

    def infer_value(self, value: Any) -> str:
        if value is self.application:
            self.imports.setdefault('logos_cdi.application', set()).add('Application')
            return 'Application'
        if isinstance(value, (AbstractReference, AbstractResource)):
            return 'Any'
        if isinstance(value, dict):
            return 'dict[str, Any]'
        if isinstance(value, list):
            return 'list[Any]'
        klass = type(value)
        if klass in self.builtin_types:
            return self.builtin_types[klass]
        return 'Any'

    def infer_reference(self, reference: AbstractReference, resources: Mapping[str, AbstractResource], seen: frozenset) -> str:
        if isinstance(reference, Class):
            try:
                return self.class_type(reference.get(None, ''))
            except Exception:
                return 'Any'
        if isinstance(reference, CurrentContext):
            self.imports.setdefault('logos_cdi.abstract', set()).add('AbstractContext')
            return 'AbstractContext'
        if isinstance(reference, Reference):
            if reference.resource_name in seen:
                return 'Any'
            target = resources.get(reference.resource_name)
            if target is None:
                return 'Any'
            return self.infer(target, resources, seen | {reference.resource_name})
        if isinstance(reference, Group):
            return 'Mapping[str, Any]'
        return 'Any'

    def infer(self, resource: AbstractResource, resources: Mapping[str, AbstractResource], seen: frozenset = frozenset()) -> str:
        if isinstance(resource, Parameter):
            return self.infer_value(resource._value)
        if isinstance(resource, Service):
            return self.infer_reference(resource._class_or_factory, resources, seen)
        if isinstance(resource, AbstractReference):
            return self.infer_reference(resource, resources, seen)
        return 'Any'

    def types(self) -> Mapping[str, str]:
        resources = self.collect()
        return {resource_name: self.infer(resource, resources) for resource_name, resource in sorted(resources.items())}

    def generate(self) -> str:
        self.imports.setdefault('logos_cdi.application', set()).add('Application')
        types = self.types()
        lines = [
            '# Gerado por \'logos dev:types:stub\'. Não edite manualmente.',
            'from typing import Any, Literal, Mapping, overload',
            '',
        ]
        for module_path in sorted(self.imports):
            names = ', '.join(sorted(self.imports[module_path]))
            lines.append(f'from {module_path} import {names}')
        lines.append('')
        lines.append('')
        for resource_name, type_name in types.items():
            lines.append('@overload')
            lines.append(f'def typed_get(application: Application, name: {resource_name!r}) -> {type_name}: ...')
            lines.append('')
            lines.append('')
        lines.append('def typed_get(application: Application, name: str) -> Any:')
        lines.append('    return application.get(name)')
        lines.append('')
        return '\n'.join(lines)


class GenerateStubsCommand(AbstractCommand):

    def __init__(self, application: Application) -> None:
        super().__init__()
        self.application = application

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        argument_parser.add_argument('--output', default='typed_resources.py')
        super().define_arguments(argument_parser)

    def execute(self) -> None:
        generator = StubGenerator(self.application)
        content = generator.generate()
        output = Path(self.arguments.output)
        output.write_text(content, encoding='utf-8')
        print(f'stubs: {len(generator.types())} recursos -> {output}')


class DumpTypesCommand(AbstractCommand):

    def __init__(self, application: Application) -> None:
        super().__init__()
        self.application = application

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        argument_parser.add_argument('--output', default=None)
        super().define_arguments(argument_parser)

    def execute(self) -> None:
        types = StubGenerator(self.application).types()
        content = dumps({'resources': dict(types)}, indent=2, ensure_ascii=False)
        if self.arguments.output is None:
            print(content)
            return
        output = Path(self.arguments.output)
        output.write_text(content + '\n', encoding='utf-8')
        print(f'stubs: {len(types)} recursos -> {output}')
