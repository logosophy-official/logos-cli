from datetime import datetime, timezone


class CronSchedule:
    """Expressão cron (5 campos) com cálculo de próxima execução (UTC)."""

    def __init__(self, expr: str):
        croniter = self._load_croniter()
        if not croniter.is_valid(expr):
            raise ValueError(f'expressão cron inválida: {expr!r}')
        self.expr = expr

    def next_after(self, ts: float) -> float:
        croniter = self._load_croniter()
        start = datetime.fromtimestamp(ts, tz=timezone.utc)
        return croniter(self.expr, start).get_next(float)

    @staticmethod
    def _load_croniter():
        try:
            from croniter import croniter
            return croniter
        except ImportError as exc:
            raise ImportError(
                'pacote croniter ausente: instale o extra, ex.: uv add "logos-cli[cluster]"'
            ) from exc
