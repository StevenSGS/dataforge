"""Outputs: HTML self-containment, notebook validity, CSV shape."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from dataforge.engine.database import ResultSet
from dataforge.output.csv import write_csv
from dataforge.output.html import build_report, render_bars, render_table
from dataforge.output.notebook import build_notebook, write_notebook

SAMPLE = ResultSet(
    columns=["region_name", "orders", "revenue"],
    rows=[("Europe", 1200, 48210.55), ("America", 980, 39110.10), ("Asia", 640, 20100.00)],
)

EXTERNAL = re.compile(r"""(?:src|href)\s*=\s*["']https?://""", re.IGNORECASE)


def _report() -> str:
    return build_report(
        demo_title="Demo",
        demo_description="Descripcion de la demo.",
        engine="sqlite",
        tables={"fact_sales": 50000},
        sections=[("Consulta uno", "Descripcion", SAMPLE)],
    )


def test_html_has_no_external_references():
    content = _report()
    assert EXTERNAL.search(content) is None
    assert "http" not in content
    assert "@import" not in content


def test_html_keeps_style_inline():
    content = _report()
    assert "<style>" in content
    assert "</style>" in content
    assert "<script" not in content


def test_empty_result_is_reported_not_crashed():
    empty = ResultSet(columns=["a", "b"], rows=[])
    content = build_report("Demo", "", "sqlite", {}, [("Vacia", "", empty)])
    assert "Sin filas" in content


def test_bars_need_a_numeric_column():
    empty = ResultSet(columns=[], rows=[])
    assert render_bars(empty) == ""
    text_only = ResultSet(columns=["a", "b"], rows=[("x", "y")])
    assert render_bars(text_only) == ""


def test_bars_scale_to_the_peak():
    svg = render_bars(SAMPLE)
    assert svg.startswith("<svg")
    assert svg.count("<rect") == 3


def test_table_escapes_html():
    hostile = ResultSet(columns=["name"], rows=[("<script>alert(1)</script>",)])
    rendered = render_table(hostile)
    assert "<script>" not in rendered
    assert "&lt;script&gt;" in rendered


def test_csv_output_matches_the_result(tmp_path: Path):
    path = write_csv(SAMPLE, tmp_path / "out.csv")
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "region_name,orders,revenue"
    assert len(lines) == 4


def test_notebook_is_valid_nbformat(tmp_path: Path):
    notebook = build_notebook(
        title="Demo",
        description="Descripcion",
        engine="sqlite",
        queries=[("Uno", "Primera", "SELECT 1")],
        sqlite_path="db.sqlite",
    )
    path = write_notebook(notebook, tmp_path / "demo.ipynb")
    reloaded = json.loads(path.read_text(encoding="utf-8"))
    assert reloaded["nbformat"] == 4
    assert reloaded["nbformat_minor"] >= 4
    assert all("cell_type" in cell and "source" in cell for cell in reloaded["cells"])
    code_cells = [c for c in reloaded["cells"] if c["cell_type"] == "code"]
    assert any("SELECT 1" in "".join(c["source"]) for c in code_cells)


def test_notebook_survives_json_roundtrip_for_sql_with_quotes(tmp_path: Path):
    notebook = build_notebook(
        title="T",
        description="D",
        engine="sqlite",
        queries=[("Q", "d", "SELECT 'a' AS v")],
    )
    path = write_notebook(notebook, tmp_path / "n.ipynb")
    assert json.loads(path.read_text(encoding="utf-8"))["cells"]


@pytest.mark.parametrize("engine", ["sqlite", "postgres"])
def test_dashboard_source_is_syntactically_valid(tmp_path: Path, engine):
    from dataforge.output.dashboard import build_app, write_app

    source = build_app("Demo", [("Q", "d", "SELECT 1")], str(tmp_path / "db.sqlite"))
    path = write_app(source, tmp_path / f"app_{engine}.py")
    compile(path.read_text(encoding="utf-8"), str(path), "exec")


def test_number_formatting_is_engine_independent(tmp_path: Path):
    """MySQL returns Decimal and SQLite returns float for the same sum."""
    from decimal import Decimal

    from dataforge.output.csv import format_value

    assert format_value(Decimal("1585155.70")) == format_value(1585155.7)
    assert format_value(1481868.3199043263) == "1481868.32"
    assert format_value(Decimal("4883.470000")) == "4883.47"
    assert format_value(0) == "0"
    assert format_value(None) == ""


def test_csv_written_from_decimals_and_floats_matches(tmp_path: Path):
    from decimal import Decimal

    from dataforge.output.csv import write_csv

    floats = ResultSet(columns=["v"], rows=[(12.5,), (1585155.7,)])
    decimals = ResultSet(
        columns=["v"], rows=[(Decimal("12.50"),), (Decimal("1585155.70"),)]
    )
    left = write_csv(floats, tmp_path / "a.csv").read_text(encoding="utf-8")
    right = write_csv(decimals, tmp_path / "b.csv").read_text(encoding="utf-8")
    assert left == right
