from logos_cdi.application import Application

from example import ExampleModule
from logos_cli import CLIModule

app = Application(
    modules=[
        CLIModule(),
        ExampleModule(),
    ]
)
