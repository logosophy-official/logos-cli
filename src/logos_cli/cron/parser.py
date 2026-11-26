import re

from .error import CronError

MONTH_NAMES = {
    'JAN': 1, 'FEB': 2, 'MAR': 3, 'APR': 4, 'MAY': 5, 'JUN': 6,
    'JUL': 7, 'AUG': 8, 'SEP': 9, 'OCT': 10, 'NOV': 11, 'DEC': 12,
}

WEEKDAY_NAMES = {
    'SUN': 0, 'MON': 1, 'TUE': 2, 'WED': 3, 'THU': 4, 'FRI': 5, 'SAT': 6,
}

FIELDS = ['minuto', 'hora', 'dia do mês', 'mês', 'dia da semana']

_VALUE = r'(?:[A-Za-z]{3}|[0-9]+)'
_ITEM_RE = re.compile(rf'^(?P<base>\*|{_VALUE}(?:-{_VALUE})?)(?:/(?P<step>[0-9]+))?$')


def _resolve(value, names, label):
    if isinstance(value, str):
        if names is None or value not in names:
            expected = f', esperados: {", ".join(names)}' if names else ''
            raise CronError(f'nome inválido para {label}: {value!r}{expected}')
        return names[value]
    return value


def _expand(items, low, high, names, label):
    values = set()
    for kind, start, end, step in items:
        if step is not None and step < 1:
            raise CronError(f'passo inválido para {label}: {step} (mínimo 1)')
        if kind == 'any':
            start, end, step = low, high, step or 1
        elif kind == 'single':
            start = _resolve(start, names, label)
            if start < low or start > high:
                raise CronError(f'valor {start} fora do intervalo [{low}, {high}] para {label}')
            if step is None:
                values.add(start)
                continue
            end = high
        else:
            start = _resolve(start, names, label)
            end = _resolve(end, names, label)
            if start > end:
                raise CronError(f'intervalo invertido para {label}: {start}-{end}')
            step = step or 1
        for value in range(start, end + 1, step):
            if value < low or value > high:
                raise CronError(f'valor {value} fora do intervalo [{low}, {high}] para {label}')
            values.add(value)
    if not values:
        raise CronError(f'campo de {label} não produz nenhum valor')
    return values


def _has_star(items):
    return any(kind == 'any' for kind, *_ in items)


def _token(value: str):
    return int(value) if value.isdigit() else value.upper()


def _parse_field(text: str, label: str, notation: str) -> list:
    items = []
    for part in text.split(','):
        match = _ITEM_RE.match(part)
        if match is None:
            raise CronError(f'notação {notation!r}: erro de sintaxe no campo {label}: {part!r}')
        base = match.group('base')
        step = int(match.group('step')) if match.group('step') is not None else None
        if base == '*':
            items.append(('any', None, None, step))
        elif '-' in base:
            start, end = base.split('-', 1)
            items.append(('span', _token(start), _token(end), step))
        else:
            items.append(('single', _token(base), None, step))
    return items


def parse(notation: str) -> dict:
    notation = notation.strip()
    parts = notation.split()
    if len(parts) != 5:
        raise CronError(f'notação {notation!r}: esperados 5 campos ({" ".join(FIELDS)}), recebidos {len(parts)}')
    minute, hour, day, month, weekday = (
        _parse_field(part, label, notation) for part, label in zip(parts, FIELDS)
    )
    weekday_values = _expand(weekday, 0, 7, WEEKDAY_NAMES, 'dia da semana')
    if 7 in weekday_values:
        weekday_values.discard(7)
        weekday_values.add(0)
    return {
        'minute': _expand(minute, 0, 59, None, 'minuto'),
        'hour': _expand(hour, 0, 23, None, 'hora'),
        'day': _expand(day, 1, 31, None, 'dia do mês'),
        'month': _expand(month, 1, 12, MONTH_NAMES, 'mês'),
        'weekday': weekday_values,
        'day_star': _has_star(day),
        'weekday_star': _has_star(weekday),
    }
