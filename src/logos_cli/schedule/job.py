from dataclasses import dataclass, asdict, field
from typing import Any, Mapping, Optional


@dataclass
class ScheduleJob:
    """Job agendado: comando logos a executar num cron, com target de onde roda."""

    name: str
    cron: str
    command: str
    args: list = field(default_factory=list)
    target: str = 'any'
    enabled: bool = True
    next_run: float = 0.0
    last_run: Optional[float] = None
    last_result: str = ''

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> 'ScheduleJob':
        return cls(
            name=data['name'],
            cron=data['cron'],
            command=data['command'],
            args=list(data.get('args') or []),
            target=data.get('target', 'any'),
            enabled=bool(data.get('enabled', True)),
            next_run=float(data.get('next_run', 0.0)),
            last_run=data.get('last_run'),
            last_result=data.get('last_result', ''),
        )
