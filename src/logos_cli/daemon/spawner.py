import subprocess
import sys

WORKER_BOOTSTRAP = 'from logos_cli.management import main; main()'


class LocalSpawner:
    """Spawna o worker do daemon como subprocesso local (`logos daemon-worker`)."""

    def spawn(self, name: str, command: list) -> int:
        argv = [sys.executable, '-c', WORKER_BOOTSTRAP, 'daemon-worker', '--name', name, '--', *command]
        process = subprocess.Popen(argv)
        return process.pid
