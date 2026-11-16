from logos_cli.abstract import AbstractCommand


class ListCommand(AbstractCommand):
    """logos daemon list — tabela dos daemons com status real (heartbeat vivo = running)."""

    def __init__(self, context, ui):
        super().__init__()
        self._context = context
        self._ui = ui

    def execute(self):
        registry = self._context.get('daemon.registry')
        transport = self._context.get('cluster.transport')
        keys = self._context.get('cluster.keys')
        daemons = registry.all()
        if not daemons:
            self._ui.info('nenhum daemon registrado')
            return
        rows = []
        for name in sorted(daemons):
            data = daemons[name]
            status = data.get('status', '?')
            if status == 'running' and transport.get(keys.daemon_hb(name)) is None:
                status = 'stale (sem heartbeat)'
            rows.append((name, status, data.get('node', ''), data.get('pid'), data.get('restarts', 0)))
        self._ui.table(['NAME', 'STATUS', 'NODE', 'PID', 'RESTARTS'], rows, title='daemons')
