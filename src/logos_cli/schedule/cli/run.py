import argparse
from time import time

from logos_cli.abstract import AbstractCommand
from logos_cli.schedule.job import ScheduleJob


class RunCommand(AbstractCommand):
    """logos schedule run <name> — força a execução agora (fora do cron)."""

    def __init__(self, context):
        super().__init__()
        self._context = context

    def define_arguments(self, argument_parser: argparse.ArgumentParser) -> None:
        argument_parser.add_argument('name')
        super().define_arguments(argument_parser)

    def execute(self):
        registry = self._context.get('schedule.registry')
        runner = self._context.get('cluster.runner')
        data = registry.get(self.arguments.name)
        if data is None:
            print(f"job '{self.arguments.name}' não encontrado")
            return
        job = ScheduleJob.from_dict(data)
        results = runner.run(job.command, job.args, target=job.target, timeout=30.0)
        runner.print_results(results)
        ok = sum(1 for r in results if r.get('ok'))
        registry.update(job.name, last_run=time(), last_result=f'{ok}/{len(results)} ok')
