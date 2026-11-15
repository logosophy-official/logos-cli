import os
import subprocess
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).parent


def run_logos(args, env_extra=None):
    env = {
        **os.environ,
        'LOGOS_APP_URL': 'fake_app:app',
        'PYTHONPATH': str(TESTS_DIR),
    }
    if env_extra:
        env.update(env_extra)
    return subprocess.run(
        [sys.executable, '-c', 'from logos_cli.management import main; main()', *args],
        capture_output=True,
        text=True,
        env=env,
    )


def test_e2e_ping_default():
    result = run_logos(['ping'])
    assert result.returncode == 0
    assert 'ping:pong' in result.stdout


def test_e2e_ping_with_target():
    result = run_logos(['ping', '--target', 'e2e'])
    assert result.returncode == 0
    assert 'ping:e2e' in result.stdout


def test_e2e_help_lists_subcommand():
    result = run_logos(['--help'])
    assert result.returncode == 0
    assert 'ping' in result.stdout


def test_e2e_missing_command_errors():
    result = run_logos([])
    assert result.returncode != 0
    assert 'required' in result.stderr
