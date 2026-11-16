from logos_cdi.abstract import AbstractContext
from logos_cdi.application import AbstractModule, Application
from logos_cdi.container import Container
from logos_cdi.resources import Parameter

from logos_cli import CLIModule
from logos_cli.cluster import ClusterModule
from fake_app import FakeModule


class FakeRedisModule(AbstractModule):
    """Substitui o client Redis real pelo fake (o CDI resolve no contexto mais recente)."""

    def __init__(self, fake):
        self._fake = fake

    def define_context(self, context: AbstractContext) -> AbstractContext:
        return context.nested(Container({
            'cluster.redis': Parameter(self._fake),
        }))


def make_cluster_app(fake, cluster_kwargs=None, modules=None):
    return Application(modules=modules or [
        CLIModule(),
        FakeModule(),
        ClusterModule(**(cluster_kwargs or {})),
        FakeRedisModule(fake),
    ])
