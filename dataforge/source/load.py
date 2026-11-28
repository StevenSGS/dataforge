"""Load plan: how a demo's generated CSVs reach the tables that were declared.

A demo can ship two kinds of target table: a staging table filled straight from
a generated CSV, and derived tables filled by SQL that the demo also ships.
This module only knows the first kind; the SQL half belongs to the loader.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from dataforge.source.demos import Demo, DemoError
from dataforge.source.detect import read_rows


@dataclass
class LoadBatch:
    table: str
    columns: list[str]
    rows: list[tuple]


def generated_files(demo: Demo, data_dir: Path) -> dict[str, Path]:
    if not data_dir.is_dir():
        raise DemoError(f"no hay datos generados en {data_dir}")
    files = {p.stem: p for p in sorted(data_dir.glob("*.csv"))}
    if not files:
        raise DemoError(f"{data_dir} no contiene CSV")
    return files


def build_batch(demo: Demo, data_dir: Path, table_name: str, file_stem: str) -> LoadBatch:
    table = demo.model.table(table_name)
    columns = [c.name for c in table.columns if not c.autoincrement]
    path = data_dir / f"{file_stem}.csv"
    if not path.is_file():
        raise DemoError(f"falta {path.name} para la tabla {table_name}")
    header, rows = read_rows(path)
    missing = [c for c in columns if c not in header]
    if missing:
        raise DemoError(
            f"{path.name} no trae las columnas {missing} que espera {table_name}"
        )
    from dataforge.source.detect import _coerce  # noqa: PLC0415

    kinds = {c.name: c.kind for c in table.columns}
    prepared = [tuple(_coerce(row.get(c), kinds[c]) for c in columns) for row in rows]
    return LoadBatch(table=table_name, columns=columns, rows=prepared)
