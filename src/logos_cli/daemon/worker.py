import signal
import subprocess
import threading
from time import sleep, time

from logos_cli.cluster.keys import KeySpace


class DaemonWorker:
    """Processo worker do daemon: spawna o comando filho, bombeia stdout para a stream
    de logs, renova o heartbeat e, no SIGTERM, encerra o filho (stop limpo)."""

    def __init__(self, name: str, command: list, transport, keys: KeySpace, registry,
                 hb_ttl: int = 15, hb_interval: int = 5):
        self._name = name
        self._command = list(command)
        self._transport = transport
        self._keys = keys
        self._registry = registry
        self._hb_ttl = hb_ttl
        self._hb_interval = hb_interval
        self._process = None
        self._stopping = False

    def run(self) -> int:
        self._process = subprocess.Popen(
            self._command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        signal.signal(signal.SIGTERM, self._on_sigterm)
        signal.signal(signal.SIGINT, self._on_sigterm)
        heartbeat = threading.Thread(target=self._heartbeat_loop, daemon=True)
        heartbeat.start()
        self._pump_output()
        self._registry.update(self._name, status='exiting')
        code = self._process.wait()
        status = 'stopped' if self._stopping else ('exited' if code else 'finished')
        self._registry.update(self._name, status=status, pid=None, exit_code=code, ended_at=time())
        return code

    def _pump_output(self) -> None:
        for line in self._process.stdout:
            self._transport.add_log(self._name, line.rstrip('\n'))

    def _heartbeat_loop(self) -> None:
        while self._process is not None and self._process.poll() is None:
            self._transport.set_key(self._keys.daemon_hb(self._name), '1', self._hb_ttl)
            sleep(self._hb_interval)

    def _on_sigterm(self, *_args) -> None:
        self._stopping = True
        if self._process is not None and self._process.poll() is None:
            self._process.terminate()
