import argparse
from time import time
from uuid import uuid4

from logos_cli.abstract import AbstractCommand
from logos_cli.schedule.cron import CronSchedule
from logos_cli.schedule.job import ScheduleJob


class AddCommand(AbstractCommand):
    """logos schedule add "<cron>" [--name N] [--target T] -- <comando> [args...]

    Flags do próprio add vêm antes do '--'; tudo depois do '--' é o comando agendado.
    """

    def __init__(self, context, ui, splitter):
        super().__init__()
        self._context = context
        self._ui = ui
        self._splitter = splitter

    def define_arguments(self, argument_parser: argparse.ArgumentParser) -> None:
        argument_parser.add_argument('cron')
        argument_parser.add_argument('rest', nargs=argparse.REMAINDER)
        super().define_arguments(argument_parser)

    def execute(self):
        flags, command = self._splitter.split(list(self.arguments.rest))
        if not command:
            self._ui.err('informe o comando após o cron (ex.: logos schedule add "*/5 * * * *" -- ping)')
            return
        try:
            cron = CronSchedule(self.arguments.cron)
        except ValueError as exc:
            self._ui.err(str(exc))
            return
        registry = self._context.get('schedule.registry')
        name = flags.get('name') or f'{command[0]}-{uuid4().hex[:6]}'
        job = ScheduleJob(
            name=name,
            cron=self.arguments.cron,
            command=command[0],
            args=command[1:],
            target=flags.get('target', 'any'),
            next_run=cron.next_after(time()),
        )
        registry.save(name, job.to_dict())
        self._ui.ok(f"{name}  added  cron={job.cron}  target={job.target}  next_run={self._ui.fmt_ts(job.next_run)}")
