from logos_cli.cluster.keys import KeySpace


class JobLock:
    """Lock distribuído por job (SET NX PX): só um node do cluster executa o job."""

    def __init__(self, transport, keys: KeySpace, ttl: int = 60):
        self._transport = transport
        self._keys = keys
        self._ttl = ttl

    def try_lock(self, name: str) -> bool:
        return self._transport.set_nx(self._keys.lock_job(name), self._ttl)

    def release(self, name: str) -> None:
        self._transport.delete(self._keys.lock_job(name))
