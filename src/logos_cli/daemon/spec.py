from dataclasses import dataclass, asdict, field
from typing import Any, Mapping


@dataclass
class DaemonSpec:
    """Especificação de um daemon: processo a rodar e política de restart."""

    name: str
    command: list = field(default_factory=list)
    target: str = 'any'
    max_restarts: int = 3

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> 'DaemonSpec':
        return cls(
            name=data['name'],
            command=list(data.get('command') or []),
            target=data.get('target', 'any'),
            max_restarts=int(data.get('max_restarts', 3)),
        )
