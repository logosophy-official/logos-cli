from logos_cli.cluster.keys import KeySpace


class Claim:
    """Claim distribuído (SET NX) para comandos com target 'any'."""

    def __init__(self, transport, keys: KeySpace, ttl: int = 60):
        self._transport = transport
        self._keys = keys
        self._ttl = ttl

    def try_claim(self, command_id: str) -> bool:
        return self._transport.set_nx(self._keys.claim(command_id), self._ttl)
