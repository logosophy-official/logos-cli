from typing import Optional, Union, Callable, Any
from rich.console import Console as _Console
from rich.progress import Progress
from rich.text import Text
from rich.tree import Tree
from rich.live import Live
from rich.layout import Layout
from rich.prompt import Confirm, Prompt
from rich.status import Status
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown


class Console:

    def __init__(self):
        self._console = _Console()

    def log(self, text: Optional[str] = None, json: Optional[Union[dict, list]] = None):
        if text is not None and json is not None:
            raise ValueError('text and json are mutually exclusive')
        if text is not None:
            self._console.log(Text.from_markup(text))
        elif json is not None:
            self._console.print_json(data=json)
        else:
            raise ValueError('text or json required')

    def blank(self) -> None:
        self._console.print()

    def success(self, msg: str) -> None:
        self._console.print(f'[green]\\[success][/green] {msg}')

    def error(self, msg: str) -> None:
        self._console.print(f'[red]\\[error][/red] {msg}')

    def warning(self, msg: str) -> None:
        self._console.print(f'[yellow]\\[warning][/yellow] {msg}')

    def info(self, msg: str) -> None:
        self._console.print(f'[blue]\\[info][/blue] {msg}')

    def ask(self, question: str, password: bool = False, type: Callable[[str], Any] = str) -> Any:
        while True:
            raw = self._console.input(Text.from_markup(f'{question} \n'), password=password)
            try:
                return type(raw)
            except ValueError:
                self._console.print('[red]Invalid input, try again.[/red]')

    def confirm(self, question: str, default: bool = False) -> bool:
        return Confirm.ask(Text.from_markup(question), default=default, console=self._console)

    def choose(self, question: str, choices: list, default: Any = None) -> str:
        return Prompt.ask(Text.from_markup(question), choices=choices, default=default, console=self._console)

    def status(self, message: str) -> Status:
        return Status(message, console=self._console, spinner='dots', refresh_per_second=1)

    def rule(self, title: str = '') -> None:
        self._console.rule(title)

    def panel(self, content: str, title: Optional[str] = None, style: str = '') -> None:
        self._console.print(Panel(content, title=title, style=style))

    def markdown(self, text: str) -> None:
        self._console.print(Markdown(text))

    def tree(self, title: str) -> Tree:
        return Tree(title)

    def table(self, title: Optional[str] = None) -> Table:
        return Table(title=title)

    def progress(self) -> Progress:
        return Progress(console=self._console, auto_refresh=False, expand=True)

    def live(self, screen: bool = False) -> Live:
        return Live(console=self._console, auto_refresh=False, screen=screen)

    def layout(self) -> Layout:
        return Layout()
