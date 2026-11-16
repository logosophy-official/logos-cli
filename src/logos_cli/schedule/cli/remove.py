import argparse

from logos_cli.abstract import AbstractCommand


class RemoveCommand(AbstractCommand):
    """logos schedule remove <name>"""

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
        registry.delete(self.arguments.name)
        self._ui.ok(f"{self.arguments.name}  removed")
