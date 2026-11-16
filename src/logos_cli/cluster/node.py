import socket
from time import time
from uuid import uuid4

from logos_cli.cluster.config import ClusterConfig


class NodeIdentity:
    """Identidade deste node no cluster (id, hostname, tags).
    Instanciada uma única vez pelo ClusterModule e registrada como Parameter (singleton)."""

    def __init__(self, config: ClusterConfig):
        self.id = config.node_id or uuid4().hex[:12]
        self.hostname = socket.gethostname()
        self.tags = {tag.strip() for tag in config.tags.split(',') if tag.strip()}
        self.started_at = time()

    def payload(self) -> dict:
        return {
            'id': self.id,
            'hostname': self.hostname,
            'tags': sorted(self.tags),
            'started_at': self.started_at,
        }
