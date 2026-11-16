from typing import Optional


class ClusterConfig:
    """Configuração do cluster, toda vinda de env (ver ClusterModule)."""

    def __init__(self, redis_url: str = 'redis://localhost:6379/0', node_id: Optional[str] = None,
                 tags=None, prefix: str = 'logos', token: str = ''):
        self.redis_url = redis_url
        self.node_id = node_id or None
        self.tags = tags if isinstance(tags, str) else ','.join(tags or [])
        self.prefix = prefix
        self.token = token
