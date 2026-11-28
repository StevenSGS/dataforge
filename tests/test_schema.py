"""Dimensional modelling: the engine-neutral schema and its dependency order."""

from __future__ import annotations

import pytest

from dataforge.engine.schema import (
    Column,
    Model,
    SchemaError,
    Table,
    ddl_for,
    dialect_for,
)


def _star() -> Model:
    return Model(
        tables=[
            Table(
                name="fact_sales",
                columns=[
                    Column("order_id", "text", nullable=False, primary_key=True, length=10),
                    Column(
                        "customer_key",
                        "text",
                        nullable=False,
                        references=("dim_customer", "customer_key"),
                    ),
                    Column("amount", "decimal", nullable=False, precision=14, scale=2),
                ],
            ),
            Table(
                name="dim_customer",
                columns=[
                    Column(
                        "customer_key",
                        "text",
                        nullable=False,
                        primary_key=True,
                        length=10,
                    ),
                    Column("customer_name", "text", nullable=False),
                ],
            ),
        ]
    )


def test_dependencies_put_dimensions_first():
    names = [t.name for t in _star().dependencies()]
    assert names == ["dim_customer", "fact_sales"]


def test_unknown_type_is_rejected():
    with pytest.raises(SchemaError):
        Column("weird", "money")


def test_prefixed_model_rewrites_foreign_keys():
    prefixed = _star().prefixed("stg_")
    fact = prefixed.table("stg_fact_sales")
    fk = [c for c in fact.columns if c.references][0]
    assert fk.references == ("stg_dim_customer", "customer_key")


@pytest.mark.parametrize("engine", ["sqlite", "postgres", "mysql", "mssql"])
def test_every_engine_renders_the_same_model(engine):
    statements = ddl_for(_star(), engine, drop=True)
    creates = [s for s in statements if s.lstrip().upper().startswith("CREATE")]
    joined = "\n".join(creates)
    assert len(creates) == 2
    assert joined.index("dim_customer") < joined.index("fact_sales")


def test_identity_and_autoincrement_differ_per_dialect():
    model = Model(
        tables=[
            Table(
                name="dim_time",
                columns=[Column("time_key", "bigint", primary_key=True, autoincrement=True)],
            )
        ]
    )
    sqlite_sql = " ".join(ddl_for(model, "sqlite"))
    mssql_sql = " ".join(ddl_for(model, "mssql"))
    assert "AUTOINCREMENT" in sqlite_sql
    assert "IDENTITY(1,1)" in mssql_sql
    assert "AUTOINCREMENT" not in mssql_sql


def test_text_becomes_nvarchar_on_mssql_and_varchar_on_mysql():
    model = Model(tables=[Table("t", columns=[Column("name", "text", length=60)])])
    assert "NVARCHAR(60)" in " ".join(ddl_for(model, "mssql"))
    assert "VARCHAR(255)" in " ".join(ddl_for(model, "mysql"))


def test_insert_placeholder_style():
    dialect = dialect_for("postgres")
    table = _star().table("dim_customer")
    sql = dialect.insert_sql(table, ["customer_key", "customer_name"])
    assert sql.count("%s") == 2


def test_demo_models_are_consistent(demos, demo_root):
    from dataforge.source.demos import load_demo

    for name in demos:
        demo = load_demo(name, demo_root)
        referenced = {
            column.references[0]
            for table in demo.model.tables
            for column in table.columns
            if column.references
        }
        declared = set(demo.model.names())
        assert referenced <= declared, f"{name}: referencias a tablas inexistentes"
        for table in demo.model.tables:
            assert table.primary_keys or table.name.startswith("stg_"), (
                f"{name}/{table.name} sin clave primaria"
            )
