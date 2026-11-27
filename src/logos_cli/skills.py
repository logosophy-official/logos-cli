from argparse import ArgumentParser
from importlib.resources import files
from pathlib import Path

from logos_cli.abstract import AbstractCommand
from logos_cli.management import find_project_root


class SkillsCommand(AbstractCommand):
    """Copia as skills empacotadas no logos-cdi (logos_cdi/skills/<slug>/SKILL.md)
    para <raiz do projeto>/<target>/<slug>/SKILL.md, para que as IAs do projeto
    as descubram (por padrão .vibe/skills)."""

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        argument_parser.add_argument('--target', default='.vibe/skills')
        argument_parser.add_argument('--force', action='store_true')
        super().define_arguments(argument_parser)

    def execute(self) -> None:
        root = find_project_root(Path.cwd())
        target = root / self.arguments.target
        for skill_dir in sorted((files('logos_cdi') / 'skills').iterdir()):
            if not skill_dir.is_dir():
                continue
            source = skill_dir / 'SKILL.md'
            if not source.is_file():
                continue
            dest = target / skill_dir.name / 'SKILL.md'
            if dest.exists() and not self.arguments.force:
                print(f'{skill_dir.name}: já existe, pulando (use --force para sobrescrever)')
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(source.read_text(encoding='utf-8'), encoding='utf-8')
            location = dest.relative_to(root) if dest.is_relative_to(root) else dest
            print(f'{skill_dir.name}: instalado em {location}')
