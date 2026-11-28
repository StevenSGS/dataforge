"""Per-engine behaviour that only shows up against a real server."""

from __future__ import annotations

from pathlib import Path

import pytest

from dataforge.engine.schema import Column, Model, Table, ddl_for, dialect_for


def _two_demos_same_dimension() -> Model:
    return Model(
        tables=[
            Table(
                name="dim_region",
                columns=[
                    Column("region_key", "text", primary_key=True, nullable=False, length=6),
                    Column("region_name", "text", nullable=False),
                ],
            ),
            Table(
                name="fact_sales",
                columns=[
                    Column("order_id", "text", primary_key=True, nullable=False),
                    Column(
                        "region_key",
                        "text",
                        nullable=False,
                        references=("dim_region", "region_key"),
                    ),
                ],
            ),
        ]
    )


def test_mysql_disables_fk_checks_around_the_drops():
    """A shared database holds the previous demo's tables, which still hold FKs."""
    statements = ddl_for(_two_demos_same_dimension(), "mysql", drop=True)
    assert statements[0] == "SET FOREIGN_KEY_CHECKS = 0"
    drop_indexes = [i for i, s in enumerate(statements) if s.startswith("DROP")]
    on_index = statements.index("SET FOREIGN_KEY_CHECKS = 1")
    assert on_index > max(drop_indexes)
    assert any(s.startswith("CREATE") for s in statements[on_index:])


def test_other_engines_do_not_touch_fk_checks():
    for engine in ("sqlite", "postgres", "mssql"):
        joined = " ".join(ddl_for(_two_demos_same_dimension(), engine))
        assert "FOREIGN_KEY_CHECKS" not in joined


def test_mysql_drop_order_is_children_first():
    statements = [s for s in ddl_for(_two_demos_same_dimension(), "mysql") if s.startswith("DROP")]
    assert statements.index("DROP TABLE IF EXISTS `fact_sales`") < statements.index(
        "DROP TABLE IF EXISTS `dim_region`"
    )


@pytest.mark.parametrize("engine", ["sqlite", "postgres", "mysql", "mssql"])
def test_ddl_has_no_unbalanced_quotes(engine: str):
    for statement in ddl_for(_two_demos_same_dimension(), engine):
        quote = dialect_for(engine).quote
        if quote == "[":
            assert statement.count("[") == statement.count("]")
        else:
            assert statement.count(quote) % 2 == 0


def test_mssql_uses_top_instead_of_limit():
    from dataforge.engine.queries import adapt

    sql = "SELECT a FROM t\nORDER BY a\nLIMIT 10"
    adapted = adapt(sql, "mssql")
    assert adapted.startswith("SELECT TOP 10 ")
    assert "LIMIT" not in adapted


def test_mysql_percent_signs_are_not_placeholders():
    """PyMySQL reads a literal % as a format specifier when params are passed."""
    import inspect

    from dataforge.engine.database import ServerDatabase

    source = inspect.getsource(ServerDatabase._execute)
    assert "if params:" in source


def test_every_demo_ddl_parses_as_sql_text(demos, demo_root: Path):
    """Static check: no statement is empty and each ends without a trailing ';'."""
    from dataforge.source.demos import load_demo

    for name in demos:
        demo = load_demo(name, demo_root)
        for engine in ("postgres", "mysql", "mssql"):
            for statement in ddl_for(demo.model, engine):
                text = statement.strip()
                assert text, f"{name}/{engine}: sentencia vacia"
                assert not text.endswith(";"), f"{name}/{engine}: ';' sobrante"
                assert "None" not in text, f"{name}/{engine}: None interpolado"
