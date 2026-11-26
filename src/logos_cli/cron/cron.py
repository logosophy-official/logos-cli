from datetime import datetime, timedelta
from typing import NewType, cast
from logos_cli.cron.error import CronError
from logos_cli.cron.parser import parse



def _first_of_next_month(moment: datetime) -> datetime:
    if moment.month == 12:
        return moment.replace(year=moment.year + 1, month=1, day=1, hour=0, minute=0)
    return moment.replace(month=moment.month + 1, day=1, hour=0, minute=0)


def _day_matches(moment: datetime, fields) -> bool:
    day_ok = moment.day in fields['day']
    weekday_ok = ((moment.weekday() + 1) % 7) in fields['weekday']
    if fields['day_star'] or fields['weekday_star']:
        return day_ok and weekday_ok
    return day_ok or weekday_ok




class Cron:

    Notation = NewType('Notation', str)

    def parse(self, notation: Notation) -> dict:
        return parse(notation)

    def next(self, notation: Notation, now: datetime | None = None) -> datetime:
        fields = parse(notation)
        if now is None:
            now = datetime.now()
        candidate = now.replace(second=0, microsecond=0) + timedelta(minutes=1)
        limit = candidate + timedelta(days=366 * 5)
        while candidate <= limit:
            if candidate.month not in fields['month']:
                candidate = _first_of_next_month(candidate)
                continue
            if not _day_matches(candidate, fields):
                candidate = (candidate + timedelta(days=1)).replace(hour=0, minute=0)
                continue
            if candidate.hour not in fields['hour']:
                candidate = (candidate + timedelta(hours=1)).replace(minute=0)
                continue
            if candidate.minute not in fields['minute']:
                candidate += timedelta(minutes=1)
                continue
            return candidate
        raise CronError(f'notação {notation!r}: nenhuma próxima execução nos próximos 5 anos '
                        f'(verifique dia do mês e mês, ex.: 31 de fevereiro)')

