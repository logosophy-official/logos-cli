import json


class HashStore:
    """Store genérico: um field por registro numa hash Redis, valor = JSON."""

    def __init__(self, transport, hash_key: str):
        self._transport = transport
        self._hash_key = hash_key

    def save(self, name: str, data: dict) -> None:
        self._transport.hset(self._hash_key, name, json.dumps(data))

    def get(self, name: str):
        raw = self._transport.hget(self._hash_key, name)
        return json.loads(raw) if raw else None

    def all(self) -> dict:
        return {
            name: json.loads(raw)
            for name, raw in self._transport.hgetall(self._hash_key).items()
        }

    def update(self, name: str, **fields) -> None:
        data = self.get(name) or {'name': name}
        data.update(fields)
        self.save(name, data)

    def delete(self, name: str) -> None:
        self._transport.hdel(self._hash_key, name)
