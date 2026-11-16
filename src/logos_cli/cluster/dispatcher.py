from time import time

from logos_cli.cluster.config import ClusterConfig
from logos_cli.cluster.envelope import CommandEnvelope
from logos_cli.cluster.node import NodeIdentity
from logos_cli.cluster.protocol import PING_COMMAND


class PingHandler:
    """Handler do comando interno de ping: responde pong sem executar comando local."""

    def __call__(self, envelope: CommandEnvelope) -> dict:
        return {'ok': True, 'pong': True, 'output': ''}


class CommandDispatcher:
    """Recebe um envelope da fila: valida token, filtra target, faz claim se 'any',
    resolve em handler interno (cluster.handler:*) ou executa comando local."""

    def __init__(self, node: NodeIdentity, config: ClusterConfig, matcher, claim, executor, transport, handlers: dict = None):
        self._node = node
        self._config = config
        self._matcher = matcher
        self._claim = claim
        self._executor = executor
        self._transport = transport
        self._handlers = handlers or {}

    def dispatch(self, raw: dict) -> bool:
        envelope = CommandEnvelope.from_dict(raw)
        if self._config.token and envelope.token != self._config.token:
            return False
        if not self._matcher.matches(envelope.target):
            return False
        if envelope.target == 'any' and not self._claim.try_claim(envelope.id):
            return False
        result = self._handle(envelope)
        result.update(node=self._node.id, ts=time())
        self._transport.publish_result(envelope.id, result)
        return True

    def _handle(self, envelope: CommandEnvelope) -> dict:
        handler = self._handlers.get(envelope.command)
        if handler is not None:
            return handler(envelope)
        if envelope.command == PING_COMMAND:
            return PingHandler()(envelope)
        return self._executor.execute(envelope.command, envelope.args)
