from argparse import ArgumentParser
from json import loads
from typing import Mapping
from logos_cli.abstract import AbstractCommand
from logos_cli.cron.abstract import AbstractCronRepository, AbstractCronExecutor, CronRegister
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

    def _execute(self, cron: CronRegister) -> bool:
        status = 'waiting'
        configuration = cron['configuration']
        try:
            configuration = self.executors[cron['type']].execute(configuration) or {}
        except Exception as error:
            status = 'errored'
            print(f'cron {cron["name"]}: erro ({error!r}); reagendado para a próxima execução')
        self.repository.create_or_update(
            name=cron['name'],
            notation=cron['notation'],
            cron_type=cron['type'],
            status=status,
            configuration=configuration
        )
        return status == 'waiting'

    def execute(self) -> None:
        with ThreadPoolExecutor(max_workers=self.arguments.concurrency) as executor:
            futures = [executor.submit(self._execute, cron) for cron in self.repository.find_to_process({}, self.arguments.limit)]
            results = [future.result() for future in futures]
        failed = results.count(False)
        if results:
            print(f'{len(results) - failed} cron(s) executados, {failed} com erro')
        if failed:
            raise SystemExit(1)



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
            raise SystemExit(1)



class CronStatusCommand(AbstractCommand):
    """Troca o status de um cron existente (--name): stop, remove, reactivate.
    Reativar recalcula o next_execution (dispara no próximo horário, não na hora)."""

    def __init__(self, repository: AbstractCronRepository, status: str) -> None:
        super().__init__()
        self.repository = repository
        self.status = status

    def define_arguments(self, argument_parser: ArgumentParser) -> None:
        argument_parser.add_argument('--name', required=True)
        super().define_arguments(argument_parser)

    def execute(self) -> None:
        self.repository.create_or_update(name=self.arguments.name, status=self.status)
