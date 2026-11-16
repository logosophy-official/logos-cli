import json
import time
import traceback


class Agent:
    """Agente local do node: heartbeat + consumo da fila de comandos (sem god: cada node cuida de si)."""

    def __init__(self, node, transport, heartbeat, dispatcher, block_ms: int = 5000, context=None):
        self._node = node
        self._transport = transport
        self._heartbeat = heartbeat
        self._dispatcher = dispatcher
        self._block_ms = int(block_ms)
        self._context = context

    def run_once(self) -> int:
        """Um ciclo: garante o consumer group, faz heartbeat, babysit local e consome comandos."""
        self._transport.ensure_group(self._node.id)
        self._heartbeat.beat()
        self._sidecars()
        messages = self._transport.read_commands(
            group=self._node.id,
            consumer=self._node.id,
            count=10,
            block_ms=self._block_ms,
        )
        for message_id, fields in messages:
            try:
                self._dispatcher.dispatch(json.loads(fields['data']))
            except Exception:
                traceback.print_exc()
            finally:
                self._transport.ack(self._node.id, message_id)
        return len(messages)

    def _sidecars(self) -> None:
        if self._context is None:
            return
        for name in ('daemon.babysitter', 'schedule.scheduler'):
            if self._context.has(name):
                self._context.get(name).tick()

    def run(self) -> None:
        while True:
            try:
                self.run_once()
            except Exception:
                traceback.print_exc()
                time.sleep(1)
