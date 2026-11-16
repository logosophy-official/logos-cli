import json
from time import time
from typing import Optional

from logos_cli.cluster.config import ClusterConfig
from logos_cli.cluster.keys import KeySpace


class RedisClient:
    """Cliente Redis real, criado via CDI a partir do config (import lazy do pacote redis).
    Delega qualquer chamada ao client cru via __getattr__ — nos testes, injeta-se um fake
    direto no lugar do recurso 'cluster.redis'."""

    def __init__(self, config: ClusterConfig):
        self._config = config
        self._raw = None

    @property
    def raw(self):
        if self._raw is None:
            self._raw = self._connect()
        return self._raw

    def _connect(self):
        try:
            import redis
        except ImportError as exc:
            raise ImportError(
                'pacote redis ausente: instale o extra, ex.: uv add "logos-cli[cluster]"'
            ) from exc
        return redis.Redis.from_url(self._config.redis_url, decode_responses=True)

    def __getattr__(self, name):
        return getattr(self.raw, name)


class RedisTransport:
    """I/O fino sobre o client Redis: cada método delega uma operação ao client."""

    def __init__(self, client, keys: KeySpace):
        self._r = client
        self._keys = keys

    def set_node(self, node_id: str, payload: dict, ttl: int) -> None:
        self._r.set(self._keys.node(node_id), json.dumps(payload), ex=int(ttl))

    def list_nodes(self) -> list:
        nodes = []
        for key in self._r.scan_iter(match=self._keys.nodes_pattern()):
            raw = self._r.get(key)
            if raw:
                nodes.append(json.loads(raw))
        return nodes

    def publish_command(self, envelope: dict) -> str:
        return self._r.xadd(self._keys.commands_stream(), {'data': json.dumps(envelope)})

    def ensure_group(self, group: str) -> None:
        try:
            self._r.xgroup_create(self._keys.commands_stream(), group, id='0-0', mkstream=True)
        except Exception as exc:
            if 'BUSYGROUP' not in str(exc):
                raise

    def read_commands(self, group: str, consumer: str, count: int = 10, block_ms: int = 5000) -> list:
        streams = {self._keys.commands_stream(): '>'}
        try:
            raw = self._r.xreadgroup(group, consumer, streams, count=count, block=block_ms)
        except Exception as exc:
            if 'Timeout' in type(exc).__name__:
                return []
            raise
        return self._flatten(raw)

    def ack(self, group: str, message_id: str) -> None:
        self._r.xack(self._keys.commands_stream(), group, message_id)

    def set_nx(self, key: str, ttl: int) -> bool:
        return bool(self._r.set(key, '1', nx=True, ex=int(ttl)))

    def publish_result(self, command_id: str, result: dict) -> str:
        return self._r.xadd(self._keys.results_stream(command_id), {'data': json.dumps(result)})

    def get(self, key: str):
        return self._r.get(key)

    def set_key(self, key: str, value: str, ttl: int) -> None:
        self._r.set(key, value, ex=int(ttl))

    def delete(self, key: str) -> None:
        self._r.delete(key)

    def hset(self, key: str, field: str, value: str) -> None:
        self._r.hset(key, field, value)

    def hget(self, key: str, field: str):
        return self._r.hget(key, field)

    def hgetall(self, key: str) -> dict:
        return self._r.hgetall(key) or {}

    def hdel(self, key: str, *fields: str) -> None:
        self._r.hdel(key, *fields)

    def add_log(self, name: str, line: str) -> str:
        return self._r.xadd(self._keys.daemon_logs(name), {'ts': str(time()), 'line': line})

    def read_logs(self, name: str, count: int = 100) -> list:
        stream = self._keys.daemon_logs(name)
        raw = self._r.xrevrange(stream, count=count)
        return self._flatten([(stream, raw)])

    def tail_logs(self, name: str, after: str = '$', block_s: float = 1.0, count: int = 10) -> list:
        streams = {self._keys.daemon_logs(name): after}
        raw = self._r.xread(streams, count=count, block=int(block_s * 1000))
        return self._flatten(raw)

    def read_results(self, command_id: str, after: str = '0-0', block_s: float = 1.0, count: int = 10) -> list:
        streams = {self._keys.results_stream(command_id): after}
        raw = self._r.xread(streams, count=count, block=int(block_s * 1000))
        return self._flatten(raw)

    @staticmethod
    def _flatten(raw) -> list:
        messages = []
        if not raw:
            return messages
        items = raw.items() if isinstance(raw, dict) else raw
        for _stream, entries in items:
            for message_id, fields in entries:
                messages.append((message_id, fields))
        return messages
