from os import environ, getcwd
from sys import path as PATH
from importlib import import_module
from pathlib import Path
from argparse import ArgumentParser

CURRENT_DIR = Path(getcwd())


class InvalidDirException(Exception): ...

class ApplicationNotFound(Exception): ...


def find_project_root(path: Path) -> Path:
    if (path / 'pyproject.toml').exists():
        return path
    if path.parent == path:
        raise InvalidDirException(f"You can't run \"logos\" command on {CURRENT_DIR}.")
    return find_project_root(path.parent)

PATH.append(str(find_project_root(CURRENT_DIR)))

def application_instance(value: str):
    try:
        module_url, app_var = value.rsplit(':', 1)
        return getattr(import_module(module_url), app_var)
    except Exception as e:
        raise ApplicationNotFound(f"Can't find application on \"{value}\".") from e


def main():

    parser = ArgumentParser(add_help=False)
    parser.add_argument('--app-url', type=application_instance, default=environ.get('LOGOS_APP_URL', 'main:app'))

    app = parser.parse_known_args()[0].app_url
    app.get('cli.command').execute()


