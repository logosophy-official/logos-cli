from time import time
from uuid import uuid4

from logos_cli.cluster.config import ClusterConfig
from logos_cli.cluster.envelope import CommandEnvelope
from logos_cli.cluster.keys import KeySpace
from logos_cli.cluster.node import NodeIdentity


class RemoteRunner:
    """Lado cliente: publica um comando na fila e coleta os resultados (usado por run/ping)."""

    def __init__(self, transport, keys: KeySpace, collector, node: NodeIdentity, config: ClusterConfig, ui):
        self._transport = transport
        self._keys = keys
        self._collector = collector
        self._node = node
        self._config = config
        self._ui = ui

    def run(self, command: str, args: list, target: str = 'all', timeout: float = 10.0) -> list:
        command_id = uuid4().hex
        envelope = CommandEnvelope(
            id=command_id,
            command=command,
            args=list(args),
            target=target,
            sender=self._node.id,
            token=self._config.token,
            ts=time(),
        )
        self._transport.publish_command(envelope.to_dict())
        return self._collector.collect(command_id, timeout=timeout)

    def print_results(self, results: list) -> None:
        if not results:
            self._ui.err('no results (timeout)')
            return
        ordered = sorted(results, key=lambda r: r['node'])
        rows = [
            (r['node'], 'ok' if r.get('ok') else 'error', (r.get('output') or '').strip())
            for r in ordered
        ]
        self._ui.table(['NODE', 'STATUS', 'OUTPUT'], rows, title='results')
        for r in ordered:
            if r.get('error'):
                self._ui.err(f"{r['node']}: {r['error'].strip().splitlines()[-1]}")
