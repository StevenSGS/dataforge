"""Ingest of arbitrary user files: sniffing, coercion and loading."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from dataforge.config import Profile
from dataforge.pipeline.ingest import (
    collect,
    prepare,
    resolve_column_names,
    run,
    table_name_for,
)
from dataforge.source.detect import SourceError


def _profile(tmp_path: Path) -> Profile:
    return Profile(
        database="sqlite",
        db_path=tmp_path / "ingest.db",
        outdir=tmp_path,
        outputs=("csv",),
    )


@pytest.fixture
def mixed_csv(tmp_path: Path) -> Path:
    path = tmp_path / "ventas.csv"
    path.write_text(
        "ID,ciudad,importe,fecha,activo\n"
        "1,Madrid,12.50,2024-01-05,true\n"
        "2,Malaga,8.25,2024-01-06,false\n"
        "3,,20.00,2024-01-07,true\n",
        encoding="utf-8",
    )
    return path


def test_table_name_is_safe(tmp_path: Path):
    assert table_name_for(Path("2024 ventas.csv")) == "t_2024_ventas"
    assert table_name_for(Path("Mi Tabla!!.csv")) == "mi_tabla"
    assert table_name_for(Path("___.csv")) == "table"


def test_duplicate_columns_are_renamed():
    assert resolve_column_names(["a", "a", "", "1x"], set()) == [
        "a",
        "a_2",
        "column_3",
        "c_1x",
    ]


def test_existing_names_are_respected():
    assert resolve_column_names(["date"], {"date"}) == ["date_2"]


def test_prepare_infers_types(mixed_csv: Path):
    model, columns, rows, _warnings = prepare(mixed_csv)
    kinds = {c.name: c.kind for c in model.tables[0].columns}
    assert kinds["id"] == "bigint"
    assert kinds["fecha"] == "date"
    assert kinds["activo"] == "bool"
    assert columns[0] == "id"
    assert len(rows) == 3


def test_load_reaches_sqlite(mixed_csv: Path, tmp_path: Path):
    results = run([mixed_csv], _profile(tmp_path))
    assert results[0].rows == 3
    connection = sqlite3.connect(tmp_path / "ingest.db")
    try:
        count = connection.execute("SELECT COUNT(*) FROM ventas").fetchone()[0]
        assert count == 3
        blanks = connection.execute(
            "SELECT COUNT(*) FROM ventas WHERE ciudad IS NULL"
        ).fetchone()[0]
        assert blanks == 1
    finally:
        connection.close()


def test_second_run_without_append_replaces_rows(mixed_csv: Path, tmp_path: Path):
    profile = _profile(tmp_path)
    run([mixed_csv], profile)
    run([mixed_csv], profile)
    connection = sqlite3.connect(tmp_path / "ingest.db")
    try:
        assert connection.execute("SELECT COUNT(*) FROM ventas").fetchone()[0] == 3
    finally:
        connection.close()


def test_directory_collects_every_supported_file(tmp_path: Path):
    (tmp_path / "a.csv").write_text("x\n1\n", encoding="utf-8")
    (tmp_path / "b.json").write_text('[{"x": 1}]', encoding="utf-8")
    (tmp_path / "c.png").write_bytes(b"\x89PNG")
    names = sorted(p.name for p in collect(tmp_path))
    assert names == ["a.csv", "b.json"]


def test_empty_file_is_rejected(tmp_path: Path):
    path = tmp_path / "empty.csv"
    path.write_text("a,b\n", encoding="utf-8")
    with pytest.raises(SourceError):
        prepare(path)


def test_unsupported_extension_is_rejected(tmp_path: Path):
    path = tmp_path / "book.xlsx"
    path.write_bytes(b"PK")
    with pytest.raises(SourceError):
        collect(path)


def test_json_records_load(tmp_path: Path):
    path = tmp_path / "records.json"
    path.write_text('[{"id": 1, "name": "a"}, {"id": 2, "name": "b"}]', encoding="utf-8")
    results = run([path], _profile(tmp_path))
    assert results[0].rows == 2
    assert results[0].table == "records"
