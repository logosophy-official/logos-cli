from logos_cli.cluster.config import ClusterConfig


class KeySpace:
    """Monta os nomes das chaves Redis a partir do prefixo configurado."""

    def __init__(self, config: ClusterConfig):
        self._prefix = config.prefix

    def __call__(self, *parts: str) -> str:
        return ':'.join([self._prefix, *parts])

    def node(self, node_id: str) -> str:
        return self('nodes', node_id)

    def nodes_pattern(self) -> str:
        return self('nodes', '*')

    def commands_stream(self) -> str:
        return self('cluster', 'commands')

    def results_stream(self, command_id: str) -> str:
        return self('cluster', 'results', command_id)

    def claim(self, command_id: str) -> str:
        return self('claim', command_id)

    def daemons_hash(self) -> str:
        return self('daemons')

    def daemon_hb(self, name: str) -> str:
        return self('daemon', 'hb', name)

    def daemon_logs(self, name: str) -> str:
        return self('logs', name)

    def schedule_hash(self) -> str:
        return self('schedule')

    def lock_job(self, name: str) -> str:
        return self('lock', 'job', name)
