from os import environ

from logos_cdi.application import Application

from example import ExampleModule
from logos_cli import CLIModule
from logos_cli.cluster import ClusterModule
from logos_cli.daemon import DaemonModule
from logos_cli.schedule import ScheduleModule

app = Application(
    modules=[
        CLIModule(),
        ExampleModule(),
        ClusterModule(
            redis_url=environ.get('LOGOS_REDIS_URL', 'redis://localhost:6379/0'),
            node_id=environ.get('LOGOS_NODE_ID'),
            tags=environ.get('LOGOS_NODE_TAGS', ''),
            prefix=environ.get('LOGOS_KEY_PREFIX', 'logos'),
            token=environ.get('LOGOS_CLUSTER_TOKEN', ''),
        ),
        DaemonModule(),
        ScheduleModule(),
    ]
)
