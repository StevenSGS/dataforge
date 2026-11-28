"""Analytic queries against SQLite: every demo must return real rows."""

from __future__ import annotations

import sqlite3

import pytest

from dataforge.engine.queries import adapt, is_read_only
from dataforge.source.demos import DEMOS_DIR, list_demos, load_demo


@pytest.mark.parametrize("demo_name", [d.name for d in list_demos() if not d.requires_source])
def test_every_query_returns_rows(demo_name, sqlite_db, generated):
    """ecommerce is loaded in the shared fixture; air-quality loads its own file."""
    if demo_name != "ecommerce":
        pytest.skip("cubierto por test_air_quality_queries")
    demo = load_demo(demo_name, DEMOS_DIR)
    connection = sqlite3.connect(sqlite_db)
    try:
        for query in demo.queries:
            cursor = connection.execute(query.sql)
            rows = cursor.fetchall()
            assert rows, f"{demo_name}/{query.name} no devolvio filas"
            assert cursor.description, f"{demo_name}/{query.name} sin columnas"
    finally:
        connection.close()


def test_air_quality_queries(tmp_path, generated):
    from dataforge.config import Profile
    from dataforge.pipeline.runner import run

    path = tmp_path / "aq.db"
    profile = Profile(
        demo="air-quality",
        database="sqlite",
        outputs=("csv",),
        db_path=path,
        outdir=tmp_path,
    )
    run("air-quality", profile, data_dir=generated / "air-quality")
    demo = load_demo("air-quality", DEMOS_DIR)
    connection = sqlite3.connect(path)
    try:
        for query in demo.queries:
            rows = connection.execute(query.sql).fetchall()
            assert rows, f"air-quality/{query.name} no devolvio filas"
    finally:
        connection.close()


def test_queries_are_read_only():
    for demo in list_demos():
        for query in demo.queries:
            assert is_read_only(query.sql), f"{demo.name}/{query.name} no es SELECT"


def test_limit_becomes_top_on_mssql():
    sql = "SELECT a FROM t\nORDER BY a DESC\nLIMIT 10"
    assert adapt(sql, "mssql").startswith("SELECT TOP 10 ")
    assert "LIMIT" not in adapt(sql, "mssql")
    assert adapt(sql, "sqlite") == sql


def test_adapt_leaves_sql_without_limit_alone():
    sql = "SELECT COUNT(*) FROM t"
    assert adapt(sql, "mssql") == sql


def test_foreign_keys_are_enforced(sqlite_db):
    connection = sqlite3.connect(sqlite_db)
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO fact_sales (order_id, date_key, customer_key, product_key,"
                " region_key, channel_key, status_key, quantity, unit_price, discount,"
                " net_amount) VALUES ('X', '2024-01-01', 'NOPE', 'PR001', 'R01', 'CH01',"
                " 'ST01', 1, 1.0, 0, 1.0)"
            )
    finally:
        connection.close()


def test_staging_matches_fact_row_count(sqlite_db):
    connection = sqlite3.connect(sqlite_db)
    try:
        staging = connection.execute("SELECT COUNT(*) FROM stg_orders").fetchone()[0]
        fact = connection.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0]
        assert staging == fact == 50000
    finally:
        connection.close()
