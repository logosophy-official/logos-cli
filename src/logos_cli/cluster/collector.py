import json
from time import monotonic, sleep

from logos_cli.cluster.keys import KeySpace


class ResultCollector:
    """Agrega os resultados de um comando publicado na stream de results (até o timeout)."""

    def __init__(self, transport, keys: KeySpace):
        self._transport = transport
        self._keys = keys

    def collect(self, command_id: str, timeout: float = 10.0) -> list:
        deadline = monotonic() + timeout
        results = {}
        after = '0-0'
        while True:
            remaining = deadline - monotonic()
            if remaining <= 0:
                break
            messages = self._transport.read_results(command_id, after=after, block_s=min(1.0, remaining))
            if not messages:
                sleep(min(0.05, remaining))
                continue
            for _msg_id, fields in messages:
                result = json.loads(fields['data'])
                results[result['node']] = result
                after = _msg_id
        return list(results.values())
