from importlib import import_module
from os import environ
from argparse import ArgumentParser
from pathlib import Path
from sys import path as PATH


class InvalidDirException(Exception): ...


class ApplicationNotFound(Exception): ...


def find_project_root(path: Path) -> Path:
    if (path / 'pyproject.toml').exists():
        return path
    if path.parent == path:
        raise InvalidDirException(f'You can\'t run "logos" command on {path}.')
    return find_project_root(path.parent)


def application_instance(value: str):
    try:
        module_url, app_var = value.rsplit(':', 1)
        return getattr(import_module(module_url), app_var)
    except Exception as e:
        raise ApplicationNotFound(f'Can\'t find application on "{value}".') from e


def main():
    PATH.append(str(find_project_root(Path.cwd())))

    parser = ArgumentParser(add_help=False)
    parser.add_argument('--app-url', type=application_instance, default=environ.get('LOGOS_APP_URL', 'main:app'))

    app = parser.parse_known_args()[0].app_url
    app.get('cli.command').execute()
