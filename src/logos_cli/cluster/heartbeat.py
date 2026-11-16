from time import time

from logos_cli.cluster.keys import KeySpace
from logos_cli.cluster.node import NodeIdentity


class Heartbeat:
    """Renova a chave de heartbeat deste node no Redis."""

    def __init__(self, transport, keys: KeySpace, node: NodeIdentity, ttl: int = 30):
        self._transport = transport
        self._keys = keys
        self._node = node
        self._ttl = int(ttl)

    def beat(self) -> None:
        payload = {**self._node.payload(), 'ts': time()}
        self._transport.set_node(self._node.id, payload, self._ttl)
