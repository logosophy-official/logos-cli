from logos_cli.cluster.node import NodeIdentity


class TargetMatcher:
    """Decide se um target ('all', 'any', 'node:<id>', 'tag:<tag>') inclui este node."""

    def __init__(self, node: NodeIdentity):
        self._node = node

    def matches(self, target: str) -> bool:
        if target in ('all', 'any'):
            return True
        kind, _, value = target.partition(':')
        if kind == 'node':
            return value == self._node.id
        if kind == 'tag':
            return value in self._node.tags
        return False
