from contextlib import contextmanager
from datetime import datetime
from json import dumps, loads
from sqlite3 import connect, Connection
from threading import Lock
from typing import Any, Iterable, Iterator

from logos_cli.cron.abstract import AbstractCronRepository, CronRegister, CronStatus
from logos_cli.cron.cron import Cron


class SQLiteCronRepository(AbstractCronRepository):
    """Repositório de crons em SQLite, seguro para múltiplos processos:

    - journal em modo WAL (leitores não bloqueiam o escritor);
    - busy timeout de 30s (processos esperam a trava em vez de falhar);
    - transações de escrita com BEGIN IMMEDIATE (sem deadlock de upgrade de trava).

    create_or_update faz upsert do registro: com todos os campos calcula
    next_execution a partir da notação; chamado só com name+status, preserva
    os demais campos e apenas troca o status — é assim que os comandos
    cron:stop ('stopped'), cron:remove ('removed') e cron:reactivate
    ('waiting') funcionam, sem métodos dedicados. Nome inexistente sem os
    campos completos levanta ValueError. find_to_process seleciona os crons
    devidos (next_execution <= agora, status 'waiting') e os marca como
    'processing' de forma atômica, para não serem pegos duas vezes por
    executores concorrentes.
    """

    _FILTERABLE = ('name', 'notation', 'type', 'status')

    def __init__(self, filename: str, cron: Cron) -> None:
        super().__init__()
        self.cron = cron
        self._lock = Lock()
        self.connection = connect(filename, check_same_thread=False, timeout=30, isolation_level=None)
        with self._lock:
            self.connection.execute('PRAGMA journal_mode=WAL')
            self.connection.execute('PRAGMA synchronous=NORMAL')
            self.connection.execute("""
                CREATE TABLE IF NOT EXISTS cron (
                    name TEXT PRIMARY KEY,
                    notation TEXT NOT NULL,
                    next_execution TEXT NOT NULL,
                    type TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'waiting',
                    configuration TEXT NOT NULL
                )
            """)

    @contextmanager
    def _write(self) -> Iterator[Connection]:
        with self._lock:
            self.connection.execute('BEGIN IMMEDIATE')
            try:
                yield self.connection
            except BaseException:
                self.connection.execute('ROLLBACK')
                raise
            else:
                self.connection.execute('COMMIT')

    def create_or_update(self, name: str, notation: str | None = None, cron_type: str | None = None, configuration: dict[str, Any] | None = None, status: CronStatus = 'waiting') -> None:
        recompute = notation is not None
        with self._write() as conn:
            row = conn.execute(
                'SELECT notation, next_execution, type, configuration FROM cron WHERE name = ?',
                (name,),
            ).fetchone()
            if row is None:
                if notation is None or cron_type is None or configuration is None:
                    raise ValueError(f'cron não encontrado: {name!r}')
                next_execution = self.cron.next(notation).isoformat()
            else:
                old_notation, old_next_execution, old_type, old_configuration = row
                if notation is None:
                    notation = old_notation
                if cron_type is None:
                    cron_type = old_type
                if configuration is None:
                    configuration = loads(old_configuration)
                next_execution = self.cron.next(notation).isoformat() if recompute else old_next_execution
            conn.execute("""
                INSERT INTO cron (name, notation, next_execution, type, status, configuration)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    notation = excluded.notation,
                    next_execution = excluded.next_execution,
                    type = excluded.type,
                    status = excluded.status,
                    configuration = excluded.configuration
            """, (
                name,
                notation,
                next_execution,
                cron_type,
                status,
                dumps(configuration),
            ))

    def find_to_process(self, filters: dict, limit: int = 10) -> Iterable[CronRegister]:
        unknown = set(filters) - set(self._FILTERABLE)
        if unknown:
            raise ValueError(f'filtros não suportados: {", ".join(sorted(unknown))}')
        clauses = ['next_execution <= ?']
        params: list[Any] = [datetime.now().isoformat()]
        if 'status' not in filters:
            clauses.append("status = 'waiting'")
        for key in sorted(filters):
            clauses.append(f'{key} = ?')
            params.append(filters[key])
        params.append(limit)
        with self._write() as conn:
            rows = conn.execute(f"""
                UPDATE cron SET status = 'processing'
                WHERE name IN (
                    SELECT name FROM cron
                    WHERE {' AND '.join(clauses)}
                    ORDER BY next_execution ASC
                    LIMIT ?
                )
                RETURNING name, notation, next_execution, type, status, configuration
            """, params).fetchall()
        return [self._to_register(row) for row in rows]

    @staticmethod
    def _to_register(row: tuple) -> CronRegister:
        name, notation, next_execution, cron_type, status, configuration = row
        return CronRegister(
            name=name,
            notation=notation,
            type=cron_type,
            status=status,
            next_execution=datetime.fromisoformat(next_execution),
            configuration=loads(configuration),
        )
