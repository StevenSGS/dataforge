"""Ingest arbitrary user files: sniff, declare a table, load it.

This is the path for a CSV, JSON or Parquet file that does not belong to any
demo. The file is profiled, a one-table model is inferred from it, and the rows
are inserted into whichever engine the profile names. No queries are generated:
without a manifest there is nothing to ask, so the output is the schema and the
row count.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from dataforge.engine.database import Database, connect
from dataforge.engine.schema import Column, Model, Table, ddl_for
from dataforge.log import get_logger
from dataforge.source.detect import (
    SourceError,
    coerce_rows,
    model_from_rows,
    read_rows,
    sniff,
)

log = get_logger("dataforge.ingest")

SUPPORTED = {".csv", ".tsv", ".txt", ".json", ".parquet", ".pq"}


@dataclass
class IngestResult:
    table: str
    engine: str
    rows: int
    columns: list[str]
    model: Model
    output: Path | None = None
    warnings: list[str] = field(default_factory=list)


def collect(path: Path) -> list[Path]:
    """One file, or every supported file inside a directory."""
    if path.is_file():
        if path.suffix.lower() not in SUPPORTED:
            raise SourceError(f"formato no soportado: {path.suffix or path.name}")
        return [path]
    if not path.is_dir():
        raise SourceError(f"no existe: {path}")
    files = [p for p in sorted(path.iterdir()) if p.suffix.lower() in SUPPORTED]
    if not files:
        raise SourceError(f"{path} no contiene ficheros legibles")
    return files


def table_name_for(path: Path) -> str:
    stem = path.stem.lower()
    clean = "".join(c if c.isalnum() or c == "_" else "_" for c in stem)
    clean = "_".join(part for part in clean.split("_") if part)
    if not clean:
        clean = "table"
    if clean[0].isdigit():
        clean = f"t_{clean}"
    return clean[:48]


def resolve_column_names(columns: list[str], taken: set[str]) -> list[str]:
    """Clean names positionally: two columns may share the same raw header."""
    resolved: list[str] = []
    used: set[str] = set(taken)
    for index, raw in enumerate(columns, start=1):
        candidate = "".join(
            c if c.isalnum() or c == "_" else "_" for c in (raw or "").strip().lower()
        ).strip("_")
        if not candidate:
            candidate = f"column_{index}"
        if candidate[0].isdigit():
            candidate = f"c_{candidate}"
        unique = candidate
        suffix = 2
        while unique in used:
            unique = f"{candidate}_{suffix}"
            suffix += 1
        used.add(unique)
        resolved.append(unique)
    return resolved


def prepare(path: Path, table: str | None = None) -> tuple[Model, list[str], list[dict], list[str]]:
    profile = sniff(path)
    _header, rows = read_rows(path)
    if not rows:
        raise SourceError(f"{path.name} no tiene filas de datos")
    raw_columns = list(rows[0].keys())
    columns = resolve_column_names(raw_columns, set())
    # Positional rename: DictReader already collapsed duplicate headers, so the
    # mapping is built from the keys in order and applied to the values in order.
    renamed = [dict(zip(columns, row.values(), strict=False)) for row in rows]
    warnings = []
    if columns != raw_columns:
        warnings.append("se renombraron columnas vacias, repetidas o invalidas")
    model = model_from_rows(table or table_name_for(path), columns, renamed)
    if profile.kind == "csv" and profile.encoding != "utf-8":
        warnings.append(f"codificacion detectada: {profile.encoding}")
    return model, columns, renamed, warnings


def load(db: Database, model: Model, columns: list[str], rows: list[dict], drop: bool) -> int:
    for statement in ddl_for(model, db.engine, drop=drop):
        db.execute(statement)
    table = model.tables[0]
    coerced = coerce_rows(columns, rows, model)
    db.executemany(db.dialect.insert_sql(table, columns), coerced)
    return len(coerced)


def run(paths: list[Path], profile, drop: bool = True) -> list[IngestResult]:
    db = connect(profile)
    results: list[IngestResult] = []
    with db:
        for path in paths:
            model, columns, rows, warnings = prepare(path)
            table = model.tables[0].name
            log.info("cargando %s en %s (%d filas)", path.name, table, len(rows))
            count = load(db, model, columns, rows, drop)
            for warning in warnings:
                log.warning("%s: %s", path.name, warning)
            results.append(
                IngestResult(
                    table=table,
                    engine=db.engine,
                    rows=count,
                    columns=columns,
                    model=model,
                    warnings=warnings,
                )
            )
    return results


def describe(result: IngestResult) -> str:
    table = result.model.tables[0]
    lines = [f"{result.table}  {result.rows} filas  {len(table.columns)} columnas"]
    for column in table.columns:
        nulls = "NULL" if column.nullable else "NOT NULL"
        lines.append(f"  {column.name:<32} {column.kind:<8} {nulls}")
    return "\n".join(lines)


def column_summary(result: IngestResult) -> list[Column]:
    return result.model.tables[0].columns


def as_table(model: Model) -> Table:
    return model.tables[0]
