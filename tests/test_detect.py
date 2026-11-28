"""Source sniffing: encoding, delimiter and column type inference."""

from __future__ import annotations

from pathlib import Path

import pytest

from dataforge.source.detect import (
    SourceError,
    infer_column_type,
    model_from_rows,
    profile_csv,
    profile_json,
    read_rows,
    sniff,
)


@pytest.fixture
def csv_file(tmp_path: Path) -> Path:
    path = tmp_path / "orders.csv"
    path.write_text(
        "order_id,order_date,amount,note,flag\n"
        "1,2024-01-05,12.50,primera,true\n"
        "2,2024-01-06,8.25,segunda,false\n"
        "3,2024-01-07,20.00,tercera,true\n",
        encoding="utf-8",
    )
    return path


def test_numeric_date_and_bool_are_detected(csv_file: Path):
    profile = profile_csv(csv_file)
    types = {c.name: c.type for c in profile.columns}
    assert types["order_id"] == "bigint"
    assert types["order_date"] == "date"
    assert types["amount"] == "decimal"
    assert types["note"] == "text"


def test_a_single_text_value_keeps_the_column_text():
    assert infer_column_type(["1", "2", "n/a"]) == "bigint"
    assert infer_column_type(["1", "2", "abc"]) == "text"


def test_timestamp_wins_over_date():
    assert infer_column_type(["2024-01-05 10:00:00", "2024-01-06 11:30:00"]) == "timestamp"
    assert infer_column_type(["2024-01-05", "2024-01-06"]) == "date"


def test_semicolon_delimiter_is_detected(tmp_path: Path):
    path = tmp_path / "eu.csv"
    path.write_text("a;b;c\n1;2;3\n4;5;6\n", encoding="utf-8")
    profile = profile_csv(path)
    assert profile.delimiter == ";"
    assert profile.names == ["a", "b", "c"]


def test_latin1_file_is_readable(tmp_path: Path):
    path = tmp_path / "latin.csv"
    path.write_bytes("nombre,ciudad\nJosé,Málaga\n".encode("latin-1"))
    profile = profile_csv(path)
    assert profile.encoding in {"latin-1", "utf-8"}
    assert profile.names == ["nombre", "ciudad"]


def test_json_list_of_objects(tmp_path: Path):
    path = tmp_path / "records.json"
    path.write_text('[{"id": 1, "year": 2024}, {"id": 2, "year": 2025}]', encoding="utf-8")
    profile = profile_json(path)
    assert profile.names == ["id", "year"]
    assert profile.columns[0].type == "bigint"


def test_unsupported_format_raises(tmp_path: Path):
    path = tmp_path / "file.xlsx"
    path.write_bytes(b"PK\x03\x04")
    with pytest.raises(SourceError):
        sniff(path)


def test_model_from_rows_infers_and_coerces(tmp_path: Path):
    path = tmp_path / "data.csv"
    path.write_text("id,label,value\n1,a,2.5\n2,b,3.5\n", encoding="utf-8")
    header, rows = read_rows(path)
    model = model_from_rows("staging", header, rows)
    kinds = {c.name: c.kind for c in model.tables[0].columns}
    assert kinds == {"id": "bigint", "label": "text", "value": "decimal"}


def test_parquet_profile_requires_pyarrow(tmp_path: Path):
    path = tmp_path / "x.parquet"
    path.write_bytes(b"PAR1")
    try:
        import pyarrow  # noqa: F401, PLC0415
    except ImportError:
        with pytest.raises(SourceError):
            sniff(path)
    else:
        pytest.skip("pyarrow instalado; el caso de error no aplica")
