from time import time

from logos_cli.schedule.cron import CronSchedule
from logos_cli.schedule.job import ScheduleJob


class Scheduler:
    """Varre os jobs devidos deste node e executa localmente (sem fila: o agent não pode
    esperar resultado de si mesmo). Target filtra o node; 'any' é decidido pelo lock."""

    def __init__(self, registry, lock, matcher, executor):
        self._registry = registry
        self._lock = lock
        self._matcher = matcher
        self._executor = executor

    def tick(self) -> list:
        now = time()
        actions = []
        for name, data in self._registry.all().items():
            job = ScheduleJob.from_dict(data)
            if not job.enabled or job.next_run > now:
                continue
            if not self._matcher.matches(job.target):
                continue
            if job.target == 'any' and not self._lock.try_lock(job.name):
                continue
            summary = self._execute(job)
            self._registry.update(
                job.name,
                last_run=now,
                last_result=summary,
                next_run=CronSchedule(job.cron).next_after(now),
            )
            self._lock.release(job.name)
            actions.append({'job': job.name, 'result': summary})
        return actions

    def _execute(self, job: ScheduleJob) -> str:
        result = self._executor.execute(job.command, job.args)
        if not result.get('ok'):
            return f"error: {result.get('error', '').splitlines()[-1] if result.get('error') else 'erro'}"
        output = (result.get('output') or '').strip().replace('\n', ' | ')
        return f"ok: {output[:120]}" if output else 'ok'
