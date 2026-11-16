from datetime import datetime
from time import time

from rich.console import Console
from rich.table import Table


class Ui:
    """Output formatado (rich): tabelas e linhas ok/erro/info. Registrado como recurso CDI 'ui'."""

    def __init__(self):
        self.console = Console()

    def table(self, headers: list, rows: list, title: str = None) -> None:
        table = Table(title=title, header_style='bold cyan', title_style='bold', title_justify='left')
        for header in headers:
            table.add_column(str(header))
        for row in rows:
            table.add_row(*[str(cell) for cell in row])
        self.console.print(table)

    def ok(self, message: str) -> None:
        self.console.print(f'[bold green]ok[/bold green]    {message}')

    def err(self, message: str) -> None:
        self.console.print(f'[bold red]erro[/bold red]  {message}')

    def info(self, message: str) -> None:
        self.console.print(f'[cyan]{message}[/cyan]')

    def fmt_ts(self, ts) -> str:
        return datetime.fromtimestamp(float(ts)).strftime('%Y-%m-%d %H:%M:%S') if ts else '-'

    def fmt_age(self, ts) -> str:
        if not ts:
            return '-'
        delta = max(0.0, time() - float(ts))
        if delta < 60:
            return f'{int(delta)}s'
        if delta < 3600:
            return f'{int(delta // 60)}m'
        return f'{int(delta // 3600)}h'
