import time


class FakeRedis:
    """Implementação em memória dos métodos de Redis usados pelo transport (só para testes)."""

    def __init__(self):
        self.strings = {}
        self.streams = {}
        self.groups = {}
        self.hashes = {}

    def hset(self, name, field, value):
        self.hashes.setdefault(name, {})[field] = value
        return 1

    def hget(self, name, field):
        return self.hashes.get(name, {}).get(field)

    def hgetall(self, name):
        return dict(self.hashes.get(name, {}))

    def hdel(self, name, *fields):
        removed = 0
        for field in fields:
            removed += 1 if self.hashes.get(name, {}).pop(field, None) is not None else 0
        return removed

    def set(self, name, value, ex=None, nx=False):
        if nx and self.get(name) is not None:
            return None
        expires_at = time.time() + ex if ex else None
        self.strings[name] = (value, expires_at)
        return True

    def get(self, name):
        item = self.strings.get(name)
        if item is None:
            return None
        value, expires_at = item
        if expires_at and time.time() > expires_at:
            del self.strings[name]
            return None
        return value

    def delete(self, *names):
        removed = 0
        for name in names:
            removed += 1 if self.strings.pop(name, None) is not None else 0
        return removed

    def scan_iter(self, match='*'):
        prefix = match[:-1] if match.endswith('*') else match
        for name in list(self.strings):
            if name.startswith(prefix) and self.get(name) is not None:
                yield name

    def xadd(self, stream, fields):
        messages = self.streams.setdefault(stream, [])
        sequence = int(messages[-1][0].split('-')[0]) + 1 if messages else 1
        message_id = f'{sequence}-0'
        messages.append((message_id, dict(fields)))
        return message_id

    def xgroup_create(self, stream, group, id='0-0', mkstream=False):
        key = (stream, group)
        if key in self.groups:
            raise Exception('BUSYGROUP Consumer Group name already exists')
        self.groups[key] = id
        if mkstream:
            self.streams.setdefault(stream, [])
        return True

    def xreadgroup(self, groupname, consumername, streams, count=None, block=None):
        result = []
        for stream, id_spec in streams.items():
            messages = self.streams.get(stream, [])
            last = self.groups.get((stream, groupname), '0-0')
            entries = []
            for message_id, fields in messages:
                if id_spec == '>' and self._gt(message_id, last):
                    entries.append((message_id, fields))
                    self.groups[(stream, groupname)] = message_id
            if entries:
                result.append((stream, entries[:count] if count else entries))
        return result or None

    def xack(self, stream, group, *ids):
        return len(ids)

    def xrevrange(self, stream, count=None, min='-', max='+'):
        messages = self.streams.get(stream, [])
        entries = list(reversed(messages))
        return entries[:count] if count else entries

    def xrevrange(self, stream, count=None, min='-', max='+'):
        messages = self.streams.get(stream, [])
        entries = list(reversed(messages))
        return entries[:count] if count else entries

    def xread(self, streams, count=None, block=None):
        result = []
        for stream, after in streams.items():
            messages = self.streams.get(stream, [])
            entries = [(i, f) for i, f in messages if self._gt(i, after)]
            if entries:
                result.append((stream, entries[:count] if count else entries))
        return result or None

    @staticmethod
    def _gt(a, b):
        seq_a, ms_a = map(int, a.split('-'))
        seq_b, ms_b = map(int, b.split('-'))
        return (seq_a, ms_a) > (seq_b, ms_b)
