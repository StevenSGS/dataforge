"""Database adapters: one connection surface for the four supported engines.

SQLite is the reference implementation and needs nothing beyond the standard
library, which is why the tests run against it without a container. The server
engines share the DB-API shape and differ only in driver, placeholder style and
the way a statement batch is split.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from dataforge.engine.schema import Dialect, dialect_for


class DatabaseError(RuntimeError):
    """Raised when a driver is missing or a server engine cannot be reached."""


@dataclass
class ResultSet:
    columns: list[str]
    rows: list[tuple]

    def __len__(self) -> int:
        return len(self.rows)

    def as_dicts(self) -> list[dict]:
        return [dict(zip(self.columns, row, strict=True)) for row in self.rows]

    @property
    def empty(self) -> bool:
        return not self.rows


class Database:
    dialect: Dialect
    engine: str

    def connect(self) -> None: ...

    def close(self) -> None: ...

    def execute(self, statement: str, params: Sequence = ()) -> None: ...

    def execute_script(self, statements: Iterable[str]) -> None:
        for statement in statements:
            if statement.strip():
                self.execute(statement)

    def executemany(self, statement: str, rows: Sequence[Sequence]) -> None: ...

    def query(self, statement: str, params: Sequence = ()) -> ResultSet: ...

    def table_names(self) -> list[str]:
        raise NotImplementedError

    def __enter__(self) -> Database:
        self.connect()
        return self

    def __exit__(self, *exc_info) -> None:
        self.close()


class SqliteDatabase(Database):
    engine = "sqlite"

    def __init__(self, path: Path | str = ":memory:") -> None:
        self.path = path
        self.dialect = dialect_for("sqlite")
        self._conn: sqlite3.Connection | None = None

    def connect(self) -> None:
        if self._conn is not None:
            return
        target = ":memory:" if str(self.path) == ":memory:" else str(self.path)
        if target != ":memory:":
            Path(target).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(target)
        self._conn.execute("PRAGMA foreign_keys = ON")
        if target != ":memory:":
            self._conn.execute("PRAGMA journal_mode = WAL")

    def close(self) -> None:
        if self._conn is not None:
            self._conn.commit()
            self._conn.close()
            self._conn = None

    def execute(self, statement: str, params: Sequence = ()) -> None:
        assert self._conn is not None
        self._conn.execute(statement, params)

    def executemany(self, statement: str, rows: Sequence[Sequence]) -> None:
        assert self._conn is not None
        self._conn.executemany(statement, rows)

    def query(self, statement: str, params: Sequence = ()) -> ResultSet:
        assert self._conn is not None
        cursor = self._conn.execute(statement, params)
        columns = [d[0] for d in cursor.description or []]
        return ResultSet(columns=columns, rows=[tuple(r) for r in cursor.fetchall()])

    def table_names(self) -> list[str]:
        result = self.query("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        return [r[0] for r in result.rows]


_SERVER_DRIVERS = {
    "postgres": "psycopg",
    "mysql": "pymysql",
    "mssql": "pyodbc",
}


class ServerDatabase(Database):
    """PostgreSQL, MySQL/MariaDB and SQL Server over their DB-API drivers."""

    def __init__(
        self,
        engine: str,
        host: str,
        port: int,
        database: str,
        user: str,
        password: str,
    ) -> None:
        if engine not in _SERVER_DRIVERS:
            raise DatabaseError(f"motor de servidor desconocido: {engine}")
        self.engine = engine
        self.dialect = dialect_for(engine)
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self._conn = None

    def _driver(self):
        module = _SERVER_DRIVERS[self.engine]
        try:
            return __import__(module)
        except ImportError as exc:
            extra = "postgres" if self.engine == "postgres" else self.engine
            raise DatabaseError(
                f"falta el driver {module}; instala el extra: pip install 'dataforge[{extra}]'"
            ) from exc

    def connect(self) -> None:
        if self._conn is not None:
            return
        driver = self._driver()
        if self.engine == "postgres":
            self._conn = driver.connect(
                host=self.host,
                port=self.port,
                dbname=self.database,
                user=self.user,
                password=self.password,
                connect_timeout=15,
            )
        elif self.engine == "mysql":
            self._conn = driver.connect(
                host=self.host,
                port=self.port,
                database=self.database,
                user=self.user,
                password=self.password,
                connect_timeout=15,
            )
        else:
            import pyodbc  # noqa: PLC0415

            self._conn = pyodbc.connect(
                f"DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={self.host},{self.port};"
                f"DATABASE={self.database};UID={self.user};PWD={self.password};"
                "TrustServerCertificate=yes",
                timeout=15,
                autocommit=True,
            )

    def close(self) -> None:
        if self._conn is not None:
            self._conn.commit()
            self._conn.close()
            self._conn = None

    def _execute(self, cursor, statement: str, params: Sequence) -> None:
        """Skip parameter formatting when there are none.

        MySQL's driver uses ``%s`` placeholders and treats a literal ``%`` in
        the SQL as a format specifier, so analytic queries computing percentages
        fail unless the empty-parameter case bypasses interpolation.
        """
        if params:
            cursor.execute(statement, params)
        else:
            cursor.execute(statement)

    def execute(self, statement: str, params: Sequence = ()) -> None:
        assert self._conn is not None
        cursor = self._conn.cursor()
        self._execute(cursor, statement, params)
        self._conn.commit()

    def executemany(self, statement: str, rows: Sequence[Sequence]) -> None:
        assert self._conn is not None
        cursor = self._conn.cursor()
        cursor.executemany(statement, rows)
        self._conn.commit()

    def query(self, statement: str, params: Sequence = ()) -> ResultSet:
        assert self._conn is not None
        cursor = self._conn.cursor()
        self._execute(cursor, statement, params)
        columns = [d[0] for d in cursor.description or []]
        rows = [tuple(r) for r in cursor.fetchall()]
        cursor.close()
        return ResultSet(columns=columns, rows=rows)

    def table_names(self) -> list[str]:
        if self.engine == "postgres":
            sql = "SELECT tablename FROM pg_tables WHERE schemaname NOT IN ('pg_catalog','information_schema') ORDER BY 1"
        elif self.engine == "mysql":
            sql = "SELECT table_name FROM information_schema.tables WHERE table_schema = DATABASE() ORDER BY 1"
        else:
            sql = "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE='BASE TABLE' ORDER BY 1"
        return [r[0] for r in self.query(sql).rows]


DEFAULT_PORTS = {"postgres": 5432, "mysql": 3306, "mssql": 1433}


def connect(profile) -> Database:
    """Build the adapter the profile asks for, without opening the connection yet."""
    if profile.database == "sqlite":
        return SqliteDatabase(profile.db_path)
    port = profile.db_port or DEFAULT_PORTS[profile.database]
    return ServerDatabase(
        engine=profile.database,
        host=profile.db_host,
        port=port,
        database=profile.db_name,
        user=profile.db_user,
        password=profile.password,
    )
