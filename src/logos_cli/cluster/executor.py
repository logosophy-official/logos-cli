import io
import sys
import traceback
from contextlib import redirect_stdout


class LocalCommandExecutor:
    """Executa um comando local da aplicação (app.get('cli.command')) com argv temporário."""

    def __init__(self, app):
        self._app = app

    def execute(self, command: str, args: list) -> dict:
        previous_argv = sys.argv
        sys.argv = ['logos', command, *args]
        buffer = io.StringIO()
        try:
            with redirect_stdout(buffer):
                returned = self._app.get('cli.command').execute()
            return {
                'ok': True,
                'output': buffer.getvalue(),
                'return': repr(returned) if returned is not None else None,
            }
        except SystemExit as exc:
            return {
                'ok': exc.code in (0, None),
                'output': buffer.getvalue(),
                'error': f'SystemExit({exc.code})',
            }
        except Exception:
            return {
                'ok': False,
                'output': buffer.getvalue(),
                'error': traceback.format_exc(limit=3),
            }
        finally:
            sys.argv = previous_argv
