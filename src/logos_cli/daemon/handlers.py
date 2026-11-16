import os
import signal
from time import time

from logos_cli.cluster.node import NodeIdentity
from logos_cli.daemon.spec import DaemonSpec


class SpawnHandler:
    """Handler interno de spawn: roda no agent do node alvo e sobe o worker local."""

    def __init__(self, node: NodeIdentity, registry, spawner):
        self._node = node
        self._registry = registry
        self._spawner = spawner

    def __call__(self, envelope) -> dict:
        spec = DaemonSpec.from_dict(envelope.args[0])
        pid = self._spawner.spawn(spec.name, spec.command)
        self._registry.save(spec.name, {
            **spec.to_dict(),
            'node': self._node.id,
            'pid': pid,
            'status': 'running',
            'restarts': 0,
            'started_at': time(),
        })
        return {'ok': True, 'name': spec.name, 'pid': pid, 'node': self._node.id}


class StopHandler:
    """Handler interno de stop: mata o worker local (SIGTERM) e marca stopped."""

    def __init__(self, registry):
        self._registry = registry

    def __call__(self, envelope) -> dict:
        name = envelope.args[0]['name']
        data = self._registry.get(name)
        if data is None:
            return {'ok': False, 'name': name, 'error': 'not found'}
        pid = data.get('pid')
        if pid:
            try:
                os.kill(int(pid), signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                pass
        self._registry.update(name, status='stopped', pid=None, stopped_at=time())
        return {'ok': True, 'name': name}
