from logos_cli.cluster.keys import KeySpace
from logos_cli.store import HashStore


class DaemonRegistry(HashStore):
    """Registro dos daemons no hash de daemons (um field por daemon, valor = JSON)."""

    def __init__(self, transport, keys: KeySpace):
        super().__init__(transport, keys.daemons_hash())
