from dataclasses import dataclass, asdict, field
from typing import Any, Mapping


@dataclass
class CommandEnvelope:
    """Comando trafegando pela fila do cluster (serializado como JSON)."""

    id: str
    command: str
    args: list = field(default_factory=list)
    target: str = 'all'
    sender: str = ''
    token: str = ''
    ts: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> 'CommandEnvelope':
        return cls(
            id=data['id'],
            command=data['command'],
            args=list(data.get('args') or []),
            target=data.get('target', 'all'),
            sender=data.get('sender', ''),
            token=data.get('token', ''),
            ts=float(data.get('ts', 0.0)),
        )
