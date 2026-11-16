from time import time

from logos_cli.cluster.keys import KeySpace
from logos_cli.cluster.node import NodeIdentity
from logos_cli.daemon.spec import DaemonSpec


class Babysitter:
    """Varre os daemons deste node: se o heartbeat expirou e status=running,
    respawna (até max_restarts) ou marca como dead."""

    def __init__(self, node: NodeIdentity, registry, transport, keys: KeySpace, spawner, hb_ttl: int = 15, grace_s: int = None):
        self._node = node
        self._registry = registry
        self._transport = transport
        self._keys = keys
        self._spawner = spawner
        self._hb_ttl = hb_ttl
        self._grace_s = grace_s if grace_s is not None else 2 * hb_ttl

    def tick(self) -> list:
        actions = []
        now = time()
        for name, data in self._registry.all().items():
            if data.get('node') != self._node.id or data.get('status') != 'running':
                continue
            if now - float(data.get('started_at', 0)) < self._grace_s:
                continue
            if self._transport.get(self._keys.daemon_hb(name)) is not None:
                continue
            actions.append(self._handle_dead(name, data))
        return actions

    def _handle_dead(self, name: str, data: dict) -> dict:
        restarts = int(data.get('restarts', 0))
        max_restarts = int(data.get('max_restarts', 0))
        if restarts < max_restarts:
            spec = DaemonSpec(name=name, command=data.get('command', []), max_restarts=max_restarts)
            pid = self._spawner.spawn(name, spec.command)
            self._registry.update(name, status='running', pid=pid, restarts=restarts + 1, started_at=time())
            return {'action': 'respawn', 'name': name, 'pid': pid, 'restarts': restarts + 1}
        self._registry.update(name, status='dead', pid=None)
        return {'action': 'dead', 'name': name}
