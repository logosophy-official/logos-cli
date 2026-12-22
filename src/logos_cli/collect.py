from argparse import ArgumentParser
from pathlib import Path

import logos_cdi
from logos_cdi.abstract import AbstractContext
from logos_cdi.application import Application

from logos_cli.abstract import AbstractCommand
from logos_cli.console import Console
from logos_cli.management import find_project_root


def _skill_sources(application: Application) -> set[Path]:
    """Diretórios que podem empacotar skills: o projeto (app.dirname), cada
    módulo registrado na aplicação (module.dirname) e o pacote base logos_cdi."""
    sources = {application.dirname, Path(logos_cdi.__file__).parent}
    for module in application.modules:
        sources.add(module.dirname)
    return sources


def _copy_tree(source: Path, dest: Path) -> None:
    for item in sorted(source.iterdir()):
        target = dest / item.name
        if item.is_dir():
            _copy_tree(item, target)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(item.read_text(encoding='utf-8'), encoding='utf-8')


class CollectSkillsCommand(AbstractCommand):
    """Coleta skills empacotadas nos módulos da aplicação e no logos-cdi
    (padrão <dirname>/skills/<slug>/SKILL.md) e copia para
    <raiz do projeto>/<target>/<slug>/, para as IAs do projeto descobrirem
    (por padrão .agents/skills)."""

    def __init__(self, application: Application, console: Console) -> None:
        super().__init__()
        self.application = application
        self.console = console

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        argument_parser.add_argument('--target', default='.agents/skills')
        argument_parser.add_argument('--force', action='store_true')
        super().define_arguments(argument_parser)

    def execute(self) -> None:
        root = find_project_root(Path.cwd())
        target = root / self.arguments.target
        target_display = self.arguments.target

        self.console.rule('[bold cyan]Collect Skills[/bold cyan]')
        self.console.info(f'Target: [bold]{target_display}[/bold]')
        self.console.blank()

        installed: list[tuple[str, str]] = []
        skipped: list[tuple[str, str]] = []

        with self.console.status('Scanning for skills...'):
            sources = sorted(_skill_sources(self.application))

        for source in sources:
            skills_dir = source / 'skills'
            if not skills_dir.is_dir():
                continue
            for skill_dir in sorted(skills_dir.iterdir()):
                if not skill_dir.is_dir():
                    continue
                slug = skill_dir.name
                dest = target / slug
                label = f'[dim]{source.name}[/dim]:[bold]{slug}[/bold]'

                if dest.exists() and not self.arguments.force:
                    skipped.append((source.name, slug))
                    self.console.warning(f'{label} já existe, pulando [dim](use --force para sobrescrever)[/dim]')
                    continue

                with self.console.status(f'Installing {slug}...'):
                    _copy_tree(skill_dir, dest)

                location = dest.relative_to(root) if dest.is_relative_to(root) else dest
                installed.append((source.name, slug))
                self.console.success(f'{label} instalado em [cyan]{location}[/cyan]')

        self.console.blank()
        self.console.rule()

        parts = []
        if installed:
            parts.append(f'[green]{len(installed)} instalado(s)[/green]')
        if skipped:
            parts.append(f'[yellow]{len(skipped)} ignorado(s)[/yellow]')
        summary = ', '.join(parts) if parts else '[dim]Nenhuma skill encontrada[/dim]'

        self.console.panel(summary, title='Resumo', style='blue')
