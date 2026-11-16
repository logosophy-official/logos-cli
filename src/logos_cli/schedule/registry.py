from logos_cli.cluster.keys import KeySpace
from logos_cli.store import HashStore


class ScheduleRegistry(HashStore):
    """Registro dos jobs agendados no hash de schedule (um field por job, valor = JSON)."""

    def __init__(self, transport, keys: KeySpace):
        super().__init__(transport, keys.schedule_hash())
