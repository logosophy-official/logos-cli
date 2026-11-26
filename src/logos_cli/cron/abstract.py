from abc import ABC, abstractmethod
from typing import Any, TypedDict, Dict, List, Iterable, Literal
from datetime import datetime


CronStatus = Literal['waiting', 'processing', 'errored', 'stopped', 'removed']


CronRegister = TypedDict('CronRegister', {
    'name': str,
    "notation": str,
    "type": str,
    "status": CronStatus,
    "next_execution": datetime,
    "configuration": dict[str, Any]
})


class AbstractCronRepository(ABC):

    @abstractmethod
    def create_or_update(self, name: str, notation: str | None = None, cron_type: str | None = None, configuration: dict[str, Any] | None = None, status: CronStatus = 'waiting'): ...

    @abstractmethod
    def find_to_process(self, filters: dict, limit: int = 10) -> Iterable[CronRegister]: ...


class AbstractCronExecutor(ABC):

    @abstractmethod
    def validate(self, configuration: dict[str, Any]) -> Dict[str, List[str]] | bool: ...

    @abstractmethod
    def execute(self, configuration: dict[str, Any]) -> dict: ...
