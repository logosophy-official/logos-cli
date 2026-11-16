from logos_cli.abstract import AbstractCommand


class NodesCommand(AbstractCommand):
    """logos cluster nodes — tabela dos nodes vivos (heartbeat no Redis)."""

    def __init__(self, context, ui):
        super().__init__()
        self._context = context
        self._ui = ui

    def execute(self):
        nodes = self._context.get('cluster.transport').list_nodes()
        if not nodes:
            self._ui.info('no nodes online')
            return
        rows = [
            (n['id'], n.get('hostname', ''), ','.join(n.get('tags', [])), self._ui.fmt_age(n.get('started_at')))
            for n in sorted(nodes, key=lambda n: n['id'])
        ]
        self._ui.table(['NODE', 'HOSTNAME', 'TAGS', 'UP'], rows, title='nodes online')
