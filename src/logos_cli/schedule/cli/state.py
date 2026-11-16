import argparse

from logos_cli.abstract import AbstractCommand


class _StateCommand(AbstractCommand):
    enabled = True

    def __init__(self, context, ui):
        super().__init__()
        self._context = context
        self._ui = ui

    def define_arguments(self, argument_parser: argparse.ArgumentParser) -> None:
        argument_parser.add_argument('name')
        super().define_arguments(argument_parser)

    def execute(self):
        registry = self._context.get('schedule.registry')
        if registry.get(self.arguments.name) is None:
            self._ui.err(f"job '{self.arguments.name}' não encontrado")
            return
        registry.update(self.arguments.name, enabled=self.enabled)
        state = 'enabled' if self.enabled else 'disabled'
        self._ui.ok(f"{self.arguments.name}  {state}")


class EnableCommand(_StateCommand):
    """logos schedule enable <name>"""
    enabled = True


class DisableCommand(_StateCommand):
    """logos schedule disable <name>"""
    enabled = False
