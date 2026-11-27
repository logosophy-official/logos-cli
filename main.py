from logos_cdi.application import Application

from logos_cli import CLIModule

app = Application(
    modules=[
        CLIModule(),
    ]
)
