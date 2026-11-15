from os import environ
from logos_cdi.application import Application
from importlib import import_module


def main():

    module_url, app_var = environ.get('LOGOS_APP_URL', 'main:app').rsplit(':', 1)
    app = getattr(import_module(module_url), app_var)
    app.get('cli.command').execute()


