from abc import ABC, abstractmethod
from argparse import ArgumentParser


class AbstractCommand(ABC):

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        setattr(self, '_parser', argument_parser)

    @property
    def arguments(self):
        if not hasattr(self, '_parser'):
            self.define_arguments(ArgumentParser())
        return self._parser.parse_known_args()[0]

    @abstractmethod
    def execute(self): ...
