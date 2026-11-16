from logos_cli.abstract import AbstractCommand


class ListCommand(AbstractCommand):
    """logos schedule list — tabela dos jobs agendados."""

    def __init__(self, context, ui):
        super().__init__()
        self._context = context
        self._ui = ui

    def execute(self):
        jobs = self._context.get('schedule.registry').all()
        if not jobs:
            self._ui.info('nenhum job agendado')
            return
        rows = []
        for name in sorted(jobs):
            job = jobs[name]
            enabled = 'on' if job.get('enabled', True) else 'off'
            comando = ' '.join([job.get('command', '')] + list(job.get('args') or []))
            rows.append((
                name,
                job.get('cron', ''),
                comando,
                job.get('target', 'any'),
                enabled,
                self._ui.fmt_ts(job.get('next_run')),
                self._ui.fmt_ts(job.get('last_run')),
                job.get('last_result', ''),
            ))
        self._ui.table(['NAME', 'CRON', 'COMANDO', 'TARGET', 'ON', 'NEXT', 'LAST', 'RESULT'], rows, title='schedule')
