"""Pipeline: run a demo end to end against the chosen database.

Stages, in order: generate the demo files, create the schema for the engine and
load every table from the CSV the generator wrote. A demo that needs SQL of its
own ships it in ``build/`` and it runs between those two stages.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from dataforge.engine.database import Database, connect
from dataforge.engine.schema import ddl_for
from dataforge.log import get_logger
from dataforge.source.demos import Demo, load_demo, run_generator
from dataforge.source.load import build_batch

log = get_logger("dataforge.pipeline")


@dataclass
class RunResult:
    demo: str
    engine: str
    generated: dict = field(default_factory=dict)
    tables: dict[str, int] = field(default_factory=dict)

    @property
    def total_rows(self) -> int:
        return sum(self.tables.values())


def generate_data(demo: Demo, outdir: Path, source_dir: Path | None, seed: int) -> dict:
    if demo.generator is None:
        log.info("la demo %s no necesita generacion de datos", demo.name)
        return {"tables": [], "rows": 0}
    log.info("generando datos de %s en %s", demo.name, outdir)
    summary = run_generator(demo, outdir=outdir, source_dir=source_dir, seed=seed)
    log.info("datos generados: %s filas", summary.get("rows", 0))
    return summary


def create_schema(db: Database, demo: Demo, prefix: str = "") -> None:
    model = demo.model.prefixed(prefix)
    statements = ddl_for(model, db.engine, drop=True)
    log.info("creando esquema %s: %d tablas en %s", demo.name, len(model.tables), db.engine)
    db.execute_script(statements)


def count_rows(db: Database, table: str) -> int:
    return db.query(f"SELECT COUNT(*) FROM {db.dialect.ident(table)}").rows[0][0]


def load_tables(db: Database, demo: Demo, data_dir: Path, prefix: str = "") -> dict[str, int]:
    model = demo.model.prefixed(prefix)
    aligned = _prefixed_demo(demo, model)
    counts: dict[str, int] = {}
    ordered = [t.name for t in model.dependencies()]
    for table_name in ordered:
        if table_name not in demo.build_files:
            continue
        file_stem = demo.build_files[table_name]
        target = f"{prefix}{table_name}" if prefix else table_name
        batch = build_batch(aligned, data_dir, table_name, file_stem)
        table = model.table(table_name)
        log.info("cargando %s desde %s.csv (%d filas)", target, file_stem, len(batch.rows))
        db.executemany(db.dialect.insert_sql(table, batch.columns), batch.rows)
        counts[target] = len(batch.rows)
    return counts


def _prefixed_demo(demo: Demo, model) -> Demo:
    return Demo(
        name=demo.name,
        title=demo.title,
        description=demo.description,
        origin=demo.origin,
        license=demo.license,
        model=model,
        path=demo.path,
    )


def run(
    demo_name: str,
    profile,
    data_dir: Path | None = None,
    source_dir: Path | None = None,
) -> RunResult:
    demo = load_demo(demo_name)
    data_dir = Path(data_dir) if data_dir else Path("output") / "data" / demo.name
    prefix = profile.table_prefix_clean

    generated = generate_data(demo, data_dir, source_dir, profile.seed)

    db = connect(profile)
    result = RunResult(demo=demo.name, engine=db.engine, generated=generated)
    with db:
        create_schema(db, demo, prefix)
        result.tables.update(load_tables(db, demo, data_dir, prefix))
        for table in demo.model.prefixed(prefix).names():
            result.tables[table] = count_rows(db, table)
    return result
