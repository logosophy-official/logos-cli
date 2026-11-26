from argparse import ArgumentParser
from json import loads
from typing import Mapping
from logos_cli.abstract import AbstractCommand
from logos_cli.cron.abstract import AbstractCronRepository, AbstractCronExecutor, CronRegister
from logos_cli.cron.cron import Cron
from concurrent.futures import ThreadPoolExecutor



class CronExecutorCommand(AbstractCommand):

    def __init__(self, repository: AbstractCronRepository, executors: Mapping[str, AbstractCronExecutor]) -> None:
        super().__init__()
        self.repository = repository
        self.executors = executors
    
    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        argument_parser.add_argument('--limit', type=int, default=10)
        argument_parser.add_argument('--concurrency', type=int, default=1)
        super().define_arguments(argument_parser)

    def _execute(self, cron: CronRegister) -> None:
        status = 'waiting'
        configuration = cron['configuration']
        try:
            configuration = self.executors[cron['type']].execute(configuration)
        except Exception:
            status = 'errored'
        self.repository.create_or_update(
            name=cron['name'],
            notation=cron['notation'],
            cron_type=cron['type'],
            status=status,
            configuration=configuration
        )

    def execute(self) -> None:
        with ThreadPoolExecutor(max_workers=self.arguments.concurrency) as executor:
            for cron in self.repository.find_to_process({}, self.arguments.limit):
                executor.submit(self._execute, cron)




class CronRegisterCommand(AbstractCommand):

    def __init__(self, repository: AbstractCronRepository, executors: Mapping[str, AbstractCronExecutor]) -> None:
        super().__init__()
        self.repository = repository
        self.executors = executors

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        argument_parser.add_argument('--name', required=True)
        argument_parser.add_argument('--type', choices=list(self.executors.keys()), required=True)
        argument_parser.add_argument('--notation', required=True)
        argument_parser.add_argument('--configuration', type=loads, required=True)
        super().define_arguments(argument_parser)

    def execute(self):
        valid = self.executors[self.arguments.type].validate(self.arguments.configuration)
        if valid is True:
            self.repository.create_or_update(
                name=self.arguments.name,
                cron_type=self.arguments.type,
                notation=self.arguments.notation,
                configuration=self.arguments.configuration
            )
        else:
            for field, errors in valid.items():
                print(field, errors)



class CronStatusCommand(AbstractCommand):
    """Troca o status de um cron existente (--name): stop, remove, reactivate."""

    def __init__(self, repository: AbstractCronRepository, status: str) -> None:
        super().__init__()
        self.repository = repository
        self.status = status

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        argument_parser.add_argument('--name', required=True)
        super().define_arguments(argument_parser)

    def execute(self) -> None:
        self.repository.create_or_update(name=self.arguments.name, status=self.status)
