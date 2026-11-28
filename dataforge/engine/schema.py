"""Logical model and DDL generation for the four supported engines.

The model is engine-neutral. Every demo declares its tables once and the
dialect layer renders them. Keeping the model separate is what allows a demo to
answer for SQLite in a test and for SQL Server in a container run.
"""

from __future__ import annotations

from dataclasses import dataclass, field

TYPE_ALIASES = {
    "int": "int",
    "integer": "int",
    "bigint": "bigint",
    "smallint": "smallint",
    "text": "text",
    "string": "text",
    "date": "date",
    "timestamp": "timestamp",
    "decimal": "decimal",
    "float": "float",
    "double": "float",
    "bool": "bool",
    "boolean": "bool",
}


class SchemaError(ValueError):
    """Raised when a table or column declaration is inconsistent."""


@dataclass(frozen=True)
class Column:
    name: str
    type: str
    nullable: bool = True
    primary_key: bool = False
    autoincrement: bool = False
    unique: bool = False
    references: tuple[str, str] | None = None
    default: str | None = None
    precision: int = 18
    scale: int = 4
    length: int | None = None

    def __post_init__(self) -> None:
        if self.type not in TYPE_ALIASES:
            raise SchemaError(f"tipo desconocido {self.type!r} en columna {self.name!r}")

    @property
    def kind(self) -> str:
        return TYPE_ALIASES[self.type]


@dataclass
class Table:
    name: str
    columns: list[Column] = field(default_factory=list)
    schema: str | None = None
    unique_sets: list[tuple[str, ...]] = field(default_factory=list)

    def column(self, name: str) -> Column:
        for col in self.columns:
            if col.name.lower() == name.lower():
                return col
        raise KeyError(f"{self.name} no tiene columna {name}")

    @property
    def qualified(self) -> str:
        return f"{self.schema}.{self.name}" if self.schema else self.name

    @property
    def primary_keys(self) -> list[Column]:
        return [c for c in self.columns if c.primary_key]


@dataclass
class Model:
    tables: list[Table] = field(default_factory=list)

    def table(self, name: str) -> Table:
        for tbl in self.tables:
            if tbl.name.lower() == name.lower():
                return tbl
        raise KeyError(f"el modelo no tiene tabla {name}")

    def names(self) -> list[str]:
        return [t.name for t in self.tables]

    def prefixed(self, prefix: str) -> Model:
        if not prefix:
            return self
        renamed = {t.name: f"{prefix}{t.name}" for t in self.tables}
        tables = []
        for tbl in self.tables:
            columns = []
            for col in tbl.columns:
                ref = col.references
                new_ref = (renamed.get(ref[0], ref[0]), ref[1]) if ref else None
                columns.append(
                    Column(
                        name=col.name,
                        type=col.type,
                        nullable=col.nullable,
                        primary_key=col.primary_key,
                        autoincrement=col.autoincrement,
                        unique=col.unique,
                        references=new_ref,
                        default=col.default,
                        precision=col.precision,
                        scale=col.scale,
                        length=col.length,
                    )
                )
            tables.append(
                Table(
                    name=renamed[tbl.name],
                    columns=columns,
                    schema=tbl.schema,
                    unique_sets=list(tbl.unique_sets),
                )
            )
        return Model(tables=tables)

    def dependencies(self) -> list[Table]:
        """Topological order so referenced tables are created first."""
        ordered: list[Table] = []
        pending = list(self.tables)
        while pending:
            progressed = False
            for tbl in list(pending):
                deps = {c.references[0] for c in tbl.columns if c.references}
                if deps <= {t.name for t in ordered}:
                    ordered.append(tbl)
                    pending.remove(tbl)
                    progressed = True
            if not progressed:
                ordered.extend(pending)
                break
        return ordered


class Dialect:
    """Renders the engine-neutral model into one concrete SQL dialect."""

    name = "base"
    quote = '"'
    schemas = False
    paramstyle = "qmark"

    def type_sql(self, column: Column) -> str:
        kind = column.kind
        if kind == "int":
            return "INTEGER"
        if kind == "bigint":
            return "BIGINT"
        if kind == "smallint":
            return "SMALLINT"
        if kind == "text":
            return "TEXT"
        if kind == "date":
            return "DATE"
        if kind == "timestamp":
            return "TIMESTAMP"
        if kind == "decimal":
            return f"DECIMAL({column.precision},{column.scale})"
        if kind == "float":
            return "DOUBLE PRECISION"
        if kind == "bool":
            return "BOOLEAN"
        raise SchemaError(f"tipo no renderizado: {kind}")

    def ident(self, name: str) -> str:
        return f"{self.quote}{name}{self.quote}"

    def table_sql(self, table: Table) -> str:
        return self.ident(table.name)

    def create_table(self, table: Table) -> list[str]:
        lines: list[str] = []
        for col in table.columns:
            piece = f"  {self.ident(col.name)} {self.type_sql(col)}"
            if col.primary_key:
                piece += " PRIMARY KEY"
                if col.autoincrement:
                    piece += self.autoincrement_suffix(col)
            if not col.nullable and not col.primary_key:
                piece += " NOT NULL"
            if col.unique and not col.primary_key:
                piece += " UNIQUE"
            if col.default is not None and not col.primary_key:
                piece += f" DEFAULT {col.default}"
            lines.append(piece)
        for cols in table.unique_sets:
            inner = ", ".join(self.ident(c) for c in cols)
            lines.append(f"  UNIQUE ({inner})")
        for col in table.columns:
            if col.references:
                target, target_col = col.references
                lines.append(
                    f"  FOREIGN KEY ({self.ident(col.name)}) "
                    f"REFERENCES {self.ident(target)}({self.ident(target_col)})"
                )
        body = ",\n".join(lines)
        return [f"CREATE TABLE {self.table_sql(table)} (\n{body}\n)"]

    def autoincrement_suffix(self, column: Column) -> str:
        return ""

    def preamble(self, table: Table) -> list[str]:
        return []

    def drop_table(self, table: Table) -> str:
        return f"DROP TABLE IF EXISTS {self.table_sql(table)}"

    def disable_foreign_keys(self) -> list[str]:
        return []

    def enable_foreign_keys(self) -> list[str]:
        return []

    def script(self, model: Model, drop: bool = True) -> list[str]:
        statements: list[str] = []
        ordered = model.dependencies()
        if drop:
            # MySQL refuses to drop a table another one still references, and a
            # shared database may hold tables of a previous run with the same
            # names. Sibling tables from a different demo are left untouched
            # because the check is disabled only while the drops run.
            statements.extend(self.disable_foreign_keys())
            for tbl in reversed(ordered):
                statements.append(self.drop_table(tbl))
            statements.extend(self.enable_foreign_keys())
        for tbl in ordered:
            statements.extend(self.preamble(tbl))
            statements.extend(self.create_table(tbl))
        return statements

    def placeholder(self, index: int) -> str:
        return "?" if self.paramstyle == "qmark" else "%s"

    def insert_sql(self, table: Table, column_names: list[str]) -> str:
        cols = ", ".join(self.ident(c) for c in column_names)
        marks = ", ".join(self.placeholder(i + 1) for i in range(len(column_names)))
        return f"INSERT INTO {self.table_sql(table)} ({cols}) VALUES ({marks})"


class SQLiteDialect(Dialect):
    name = "sqlite"

    def type_sql(self, column: Column) -> str:
        """SQLite stores every integer as INTEGER; AUTOINCREMENT requires it."""
        if column.kind in {"int", "bigint", "smallint"}:
            return "INTEGER"
        return super().type_sql(column)

    def autoincrement_suffix(self, column: Column) -> str:
        return " AUTOINCREMENT" if column.kind in {"int", "bigint", "smallint"} else ""


class PostgresDialect(Dialect):
    name = "postgres"
    schemas = True
    paramstyle = "format"

    def type_sql(self, column: Column) -> str:
        kind = column.kind
        if kind == "int":
            return "INTEGER"
        if kind == "bigint":
            return "BIGINT"
        if kind == "smallint":
            return "SMALLINT"
        if kind == "text":
            return "TEXT"
        if kind == "date":
            return "DATE"
        if kind == "timestamp":
            return "TIMESTAMP"
        if kind == "decimal":
            return f"NUMERIC({column.precision},{column.scale})"
        if kind == "float":
            return "DOUBLE PRECISION"
        if kind == "bool":
            return "BOOLEAN"
        raise SchemaError(f"tipo no renderizado: {kind}")

    def autoincrement_suffix(self, column: Column) -> str:
        return ""


class MySQLDialect(Dialect):
    name = "mysql"
    quote = "`"
    schemas = False
    paramstyle = "format"

    def type_sql(self, column: Column) -> str:
        kind = column.kind
        if kind == "int":
            return "INT"
        if kind == "bigint":
            return "BIGINT"
        if kind == "smallint":
            return "SMALLINT"
        if kind == "text":
            return "VARCHAR(255)"
        if kind == "date":
            return "DATE"
        if kind == "timestamp":
            return "DATETIME"
        if kind == "decimal":
            return f"DECIMAL({column.precision},{column.scale})"
        if kind == "float":
            return "DOUBLE"
        if kind == "bool":
            return "TINYINT(1)"
        raise SchemaError(f"tipo no renderizado: {kind}")

    def autoincrement_suffix(self, column: Column) -> str:
        return " AUTO_INCREMENT"

    def disable_foreign_keys(self) -> list[str]:
        return ["SET FOREIGN_KEY_CHECKS = 0"]

    def enable_foreign_keys(self) -> list[str]:
        return ["SET FOREIGN_KEY_CHECKS = 1"]

    def drop_table(self, table: Table) -> str:
        return f"DROP TABLE IF EXISTS {self.table_sql(table)}"


class MSSQLDialect(Dialect):
    name = "mssql"
    quote = "["
    schemas = True
    paramstyle = "qmark"

    def ident(self, name: str) -> str:
        return f"[{name}]"

    def type_sql(self, column: Column) -> str:
        kind = column.kind
        if kind == "int":
            return "INT"
        if kind == "bigint":
            return "BIGINT"
        if kind == "smallint":
            return "SMALLINT"
        if kind == "text":
            return f"NVARCHAR({column.length or 400})"
        if kind == "date":
            return "DATE"
        if kind == "timestamp":
            return "DATETIME2"
        if kind == "decimal":
            return f"DECIMAL({column.precision},{column.scale})"
        if kind == "float":
            return "FLOAT"
        if kind == "bool":
            return "BIT"
        raise SchemaError(f"tipo no renderizado: {kind}")

    def autoincrement_suffix(self, column: Column) -> str:
        return " IDENTITY(1,1)"

    def drop_table(self, table: Table) -> str:
        return (
            f"IF OBJECT_ID('{table.qualified}', 'U') IS NOT NULL DROP TABLE {self.table_sql(table)}"
        )

    def placeholder(self, index: int) -> str:
        return "?"


DIALECTS = {
    "sqlite": SQLiteDialect,
    "postgres": PostgresDialect,
    "mysql": MySQLDialect,
    "mssql": MSSQLDialect,
}


def dialect_for(engine: str) -> Dialect:
    try:
        return DIALECTS[engine]()
    except KeyError as exc:
        raise SchemaError(f"motor sin dialecto: {engine}") from exc


def ddl_for(model: Model, engine: str, drop: bool = True) -> list[str]:
    return dialect_for(engine).script(model, drop=drop)
