import argparse

from logos_cli.abstract import AbstractCommand


class AgentCommand(AbstractCommand):
    """logos agent — sobe o agente deste node (heartbeat + consumo de comandos)."""

    def __init__(self, context):
        super().__init__()
        self._context = context

    def define_arguments(self, argument_parser: argparse.ArgumentParser) -> None:
        argument_parser.add_argument('--once', action='store_true', help='roda um único ciclo (útil p/ testes/cron)')
        super().define_arguments(argument_parser)

    def execute(self):
        agent = self._context.get('cluster.agent')
        if self.arguments.once:
            agent.run_once()
        else:
            agent.run()
