from abc import ABC, abstractmethod
from argparse import ArgumentParser



class AbstractCommand(ABC):

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        setattr(self, '_parser', argument_parser)

    def share_namespace(self, namespace) -> None:
        setattr(self, '_shared_namespace', namespace)

    @property
    def arguments(self):
        shared = getattr(self, '_shared_namespace', None)
        if shared is not None:
            return shared
        return getattr(self, '_parser', ArgumentParser()).parse_known_args()[0]

    @abstractmethod
    def execute(self): ...
