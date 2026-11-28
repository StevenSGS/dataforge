"""Command line: interactive menu on a TTY, flags everywhere.

Without a TTY the menu is never shown, so a double click or a CI job cannot hang
waiting for input. In that case the profile comes from defaults, a config file
or flags, and the run proceeds.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dataforge import __version__
from dataforge.config import (
    DATABASES,
    TRANSFORMS,
    ConfigError,
    Profile,
    default_profile,
    find_source_dir,
    source_candidates,
)
from dataforge.engine.database import DatabaseError, ResultSet, connect
from dataforge.engine.docker import PENTAHO_IMAGE, detect, has_image
from dataforge.engine.queries import adapt
from dataforge.log import get_logger, set_verbosity
from dataforge.output.csv import write_all as write_csv_all
from dataforge.output.dashboard import available as dashboard_available
from dataforge.output.dashboard import build_app, write_app
from dataforge.output.html import build_report, write_report
from dataforge.output.notebook import build_notebook, write_notebook
from dataforge.pipeline.ingest import collect as collect_sources
from dataforge.pipeline.ingest import describe as describe_ingest
from dataforge.pipeline.ingest import run as run_ingest
from dataforge.pipeline.runner import run as run_pipeline
from dataforge.source.demos import DemoError, list_demos, load_demo

log = get_logger("dataforge.cli")

DB_LABELS = {
    "sqlite": "SQLite (sin contenedor, recomendado para empezar)",
    "postgres": "PostgreSQL (contenedor)",
    "mysql": "MySQL / MariaDB (contenedor)",
    "mssql": "SQL Server (contenedor, imagen pesada)",
}
TRANSFORM_LABELS = {
    "none": "Ninguna: carga directa del CSV a la tabla",
    "pandas": "Python con pandas",
    "pentaho": "Pentaho Data Integration (contenedor)",
}
OUTPUT_LABELS = {
    "csv": "CSV por consulta",
    "html": "Informe HTML autocontenido",
    "notebook": "Notebook .ipynb ejecutable",
    "dashboard": "Dashboard Streamlit (extra)",
}


def _ask(prompt: str, options: list[tuple[str, str]], default: str) -> str:
    print("", file=sys.stderr)
    for index, (key, label) in enumerate(options, start=1):
        marker = "*" if key == default else " "
        print(f"  {index}{marker} {key:<10} {label}", file=sys.stderr)
    suffix = f" [{default}]"
    while True:
        answer = input(f"{prompt}{suffix}: ").strip()
        if not answer:
            return default
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return options[int(answer) - 1][0]
        if any(answer == key for key, _ in options):
            return answer
        print("  opcion no valida", file=sys.stderr)


def interactive_profile(base: Profile) -> Profile:
    """Menu used only when stdin is a terminal."""
    demos = list_demos()
    print(f"\nDataforge {__version__} - flujo configurable\n", file=sys.stderr)
    demo_options = [(d.name, d.title) for d in demos]
    demo = _ask("Demo o dataset", demo_options, base.demo)
    database = _ask("Motor de base de datos", list(DB_LABELS.items()), base.database)
    transform = _ask("Transformacion", list(TRANSFORM_LABELS.items()), base.transform)
    outputs: list[str] = []
    print("", file=sys.stderr)
    print("  Salidas (lista separada por comas, vacio = csv,html)", file=sys.stderr)
    for key, label in OUTPUT_LABELS.items():
        print(f"    {key:<10} {label}", file=sys.stderr)
    raw = input(f"Salidas [{'/'.join(base.outputs)}]: ").strip()
    outputs = [o.strip() for o in raw.split(",") if o.strip()] if raw else list(base.outputs)
    return base.with_overrides(
        demo=demo,
        database=database,
        transform=transform,
        outputs=tuple(outputs),
    ).validate()


def cmd_run(args, profile: Profile) -> int:
    if sys.stdin.isatty() and not getattr(args, "no_menu", False):
        profile = interactive_profile(profile)
    demo = load_demo(profile.demo)
    source_dir = resolve_source(demo, args.source)
    if demo.requires_source and source_dir is None:
        log.error(
            "la demo %s necesita datos de origen y no se encontraron en %s\n  %s",
            demo.name,
            " ni ".join(str(p) for p in source_candidates(demo.name)),
            demo.download_hint,
        )
        return 2
    if source_dir is not None and args.source is None:
        log.info("datos de origen encontrados en %s", source_dir)
    log.info(
        "flujo: demo=%s motor=%s transform=%s salidas=%s",
        profile.demo,
        profile.database,
        profile.transform,
        ",".join(profile.outputs),
    )

    if profile.transform == "pentaho" and profile.database == "sqlite":
        log.error("Pentaho necesita un motor de servidor; usa --transform pandas o none con SQLite")
        return 2

    data_dir = profile.outdir / "data" / profile.demo
    if profile.transform == "pentaho":
        result = _run_pentaho(demo, data_dir, args, profile, source_dir)
        if isinstance(result, int):
            return result
    else:
        result = run_pipeline(profile.demo, profile, data_dir=data_dir, source_dir=source_dir)

    log.info("cargadas %d filas en %d tablas", result.total_rows, len(result.tables))
    for table, count in sorted(result.tables.items()):
        log.info("  %-30s %8d", table, count)

    export(args, profile, demo, result)
    _describe_transform(profile, demo, data_dir)
    print(f"{profile.demo}: {result.total_rows} filas en {profile.database}")
    return 0


def _run_pentaho(demo, data_dir: Path, args, profile: Profile, source_dir=None):
    """Let Pentaho do the loading, then read the counts back.

    The container loads the CSV files itself, so the pipeline must not insert
    them again; it only creates the empty schema first and counts afterwards.
    """
    from dataforge.pipeline.runner import RunResult, count_rows, create_schema, generate_data
    from dataforge.transform.pentaho import PentahoError, run_demo

    generated = generate_data(demo, data_dir, source_dir, profile.seed)
    db = connect(profile)
    try:
        with db:
            create_schema(db, demo, profile.table_prefix_clean)
            try:
                status = run_demo(demo, data_dir, profile)
            except PentahoError as exc:
                log.error("%s", exc)
                return 3
            if status != 0:
                log.error("Pentaho fallo con codigo %s", status)
                return status
            result = RunResult(
                demo=demo.name, engine=db.engine, generated=generated
            )
            for table in demo.model.prefixed(profile.table_prefix_clean).names():
                result.tables[table] = count_rows(db, table)
            return result
    except DatabaseError as exc:
        log.error("%s", exc)
        return 3


def _describe_transform(profile: Profile, demo, data_dir: Path) -> None:
    if profile.transform != "pandas":
        return
    from dataforge.transform.pandas_ import PandasMissing, describe

    try:
        print(describe(demo, data_dir))
    except PandasMissing as exc:
        log.warning("%s", exc)


def export(args, profile: Profile, demo, result) -> None:
    outdir = profile.outdir
    outdir.mkdir(parents=True, exist_ok=True)
    db = connect(profile)
    queries = demo.queries
    results = {}
    with db:
        for query in queries:
            results[query.name] = db.query(adapt(query.sql, profile.database))

    written: list[str] = []
    if "csv" in profile.outputs:
        paths = write_csv_all(results, outdir / "csv")
        written += [str(p) for p in paths]

    if "html" in profile.outputs:
        demo = load_demo(profile.demo)
        sections = [(q.name, q.description, results[q.name]) for q in demo.queries]
        content = build_report(
            demo_title=demo.title,
            demo_description=demo.description,
            engine=profile.database,
            tables=result.tables,
            sections=sections,
            subtitle=demo.origin,
        )
        written.append(str(write_report(content, outdir / f"dataforge_{demo.name}.html")))

    if "notebook" in profile.outputs:
        demo = load_demo(profile.demo)
        notebook = build_notebook(
            title=demo.title,
            description=demo.description,
            engine=profile.database,
            queries=[(q.name, q.description, q.sql) for q in demo.queries],
            sqlite_path=str(profile.db_path),
        )
        written.append(
            str(write_notebook(notebook, outdir / f"dataforge_{demo.name}.ipynb"))
        )

    if "dashboard" in profile.outputs:
        if not dashboard_available():
            log.warning("dashboard omitido: instala el extra 'dashboard' para usarlo")
        else:
            demo = load_demo(profile.demo)
            source = build_app(
                demo.title,
                [(q.name, q.description, q.sql) for q in demo.queries],
                str(profile.db_path),
            )
            written.append(
                str(write_app(source, outdir / f"dataforge_dashboard_{demo.name}.py"))
            )

    for path in written:
        log.info("salida: %s", path)


def resolve_source(demo, explicit: Path | None) -> Path | None:
    """An explicit path wins; otherwise the known locations are searched."""
    if explicit is not None:
        return Path(explicit)
    if not demo.requires_source:
        return None
    return find_source_dir(demo.name)


def cmd_ingest(args, profile: Profile) -> int:
    from dataforge.source.detect import SourceError

    try:
        paths = collect_sources(args.path)
    except SourceError as exc:
        log.error("%s", exc)
        return 2
    profile.outdir.mkdir(parents=True, exist_ok=True)
    try:
        results = run_ingest(paths, profile, drop=not args.append)
    except SourceError as exc:
        log.error("%s", exc)
        return 2
    for item in results:
        print(describe_ingest(item))
    if "csv" in profile.outputs:
        from dataforge.output.csv import write_csv

        for item in results:
            target = profile.outdir / f"dataforge_{item.table}_schema.csv"
            write_csv(
                ResultSet(
                    columns=["column", "type", "nullable"],
                    rows=[(c.name, c.kind, c.nullable) for c in item.model.tables[0].columns],
                ),
                target,
            )
            log.info("salida: %s", target)
    print(f"{sum(i.rows for i in results)} filas en {profile.database}")
    return 0


def cmd_list_demos(args, profile=None) -> int:
    demos = list_demos()
    if not demos:
        log.error("no se encontro ninguna demo en demos/")
        return 1
    for demo in demos:
        print(f"{demo.name:<20} {demo.title}")
        first_line = demo.description.strip().splitlines()[0].strip()
        print(f"{'':<20} {first_line}")
        if demo.origin:
            print(f"{'':<20} origen: {demo.origin}")
        print(f"{'':<20} tablas: {', '.join(demo.table_names)}")
        if demo.rows_hint:
            print(f"{'':<20} volumen: {demo.rows_hint}")
        if demo.requires_source:
            print(f"{'':<20} datos: {demo.download_hint}")
        print(f"{'':<20} consultas: {len(demo.queries)}")
    return 0


def cmd_list_queries(args, profile=None) -> int:
    demo = load_demo(args.demo)
    for index, query in enumerate(demo.queries, start=1):
        print(f"{index}. {query.name}")
        print(f"   {query.description}")
    return 0


def cmd_check(args, profile=None) -> int:
    print(f"dataforge {__version__}")
    engine = detect()
    print(f"motor de contenedores: {engine.name if engine else 'ninguno'}")
    if engine:
        has_pentaho = has_image(engine, PENTAHO_IMAGE)
        print(f"imagen pentaho: {'presente' if has_pentaho else 'ausente'}")
        print("  obtener con: scripts/fetch_pentaho.py")
    for name in DATABASES:
        print(f"motor {name:<9} dialecto disponible")
    print(f"demos: {len(list_demos())}")
    return 0


def _add_target_flags(parser: argparse.ArgumentParser) -> None:
    """Flags shared by every command that writes to a database."""
    parser.add_argument("--database", choices=DATABASES, help="motor de base de datos")
    parser.add_argument("--outputs", help="salidas separadas por comas: csv,html,notebook,dashboard")
    parser.add_argument("--outdir", type=Path, help="directorio de salida")
    parser.add_argument("--db-path", type=Path, help="fichero de la base SQLite")
    parser.add_argument("--db-host", help="host del servidor de base de datos")
    parser.add_argument("--db-port", type=int, help="puerto del servidor")
    parser.add_argument("--db-name", help="nombre de la base")
    parser.add_argument("--db-user", help="usuario de la base")
    parser.add_argument("--table-prefix", help="prefijo para todas las tablas")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dataforge",
        description="Plataforma local de analisis de datos: fuente, motor, transformacion y salida.",
    )
    parser.add_argument("--version", action="version", version=f"dataforge {__version__}")
    parser.add_argument("-v", "--verbose", action="store_true", help="log detallado en stderr")
    parser.add_argument("--config", type=Path, help="perfil TOML a cargar")
    parser.add_argument("--no-menu", action="store_true", help="no mostrar el menu interactivo")
    parser.add_argument(
        "--list-demos", action="store_true", help="listar las demos incluidas y salir"
    )

    sub = parser.add_subparsers(dest="command")

    run = sub.add_parser("run", help="ejecutar un flujo completo")
    run.add_argument("--demo", help="demo incluida a ejecutar")
    run.add_argument("--source", type=Path, help="directorio con los datos de origen")
    run.add_argument("--transform", choices=TRANSFORMS, help="herramienta de transformacion")
    run.add_argument("--seed", type=int, help="semilla del generador de datos")
    run.add_argument("--no-menu", action="store_true", help="no mostrar el menu interactivo")
    _add_target_flags(run)
    run.set_defaults(func=cmd_run)

    ingest = sub.add_parser("ingest", help="cargar un CSV, JSON o Parquet propio")
    ingest.add_argument("path", type=Path, help="fichero o directorio de origen")
    ingest.add_argument("--append", action="store_true", help="no borrar la tabla si existe")
    _add_target_flags(ingest)
    ingest.set_defaults(func=cmd_ingest)

    demos = sub.add_parser("demos", help="listar demos incluidas")
    demos.set_defaults(func=cmd_list_demos)

    queries = sub.add_parser("queries", help="listar consultas de una demo")
    queries.add_argument("--demo", required=True)
    queries.set_defaults(func=cmd_list_queries)

    check = sub.add_parser("check", help="diagnostico del entorno")
    check.set_defaults(func=cmd_check)
    return parser


def profile_from_args(args, parser: argparse.ArgumentParser) -> Profile:
    try:
        base = default_profile(args.config)
    except ConfigError as exc:
        parser.error(str(exc))
    if args.command not in (None, "run", "ingest"):
        return base
    overrides = {
        "demo": getattr(args, "demo", None),
        "source": getattr(args, "source", None),
        "database": getattr(args, "database", None),
        "transform": getattr(args, "transform", None),
        "outdir": getattr(args, "outdir", None),
        "db_path": getattr(args, "db_path", None),
        "db_host": getattr(args, "db_host", None),
        "db_port": getattr(args, "db_port", None),
        "db_name": getattr(args, "db_name", None),
        "db_user": getattr(args, "db_user", None),
        "table_prefix": getattr(args, "table_prefix", None),
        "seed": getattr(args, "seed", None),
    }
    outputs = getattr(args, "outputs", None)
    if outputs:
        overrides["outputs"] = tuple(o.strip() for o in outputs.split(",") if o.strip())
    try:
        return base.with_overrides(**{k: v for k, v in overrides.items() if v is not None}).validate()
    except ConfigError as exc:
        parser.error(str(exc))
        raise


def _normalise(argv: list[str] | None) -> list[str]:
    """Let ``--no-menu`` and ``--config`` appear after the subcommand too."""
    argv = list(sys.argv[1:] if argv is None else argv)
    for flag in ("--no-menu", "-v", "--verbose"):
        if flag in argv:
            argv.remove(flag)
            argv.insert(0, flag)
    return argv


def _default_run_args(parser: argparse.ArgumentParser) -> argparse.Namespace:
    """No subcommand means ``run`` with every flag at its profile default."""
    defaults = parser.parse_args(["run"])
    return defaults


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(_normalise(argv))
    set_verbosity(args.verbose)
    if args.list_demos:
        return cmd_list_demos(args, None)
    if args.command is None:
        base = args
        args = _default_run_args(parser)
        args.verbose = base.verbose
        args.config = base.config
        args.no_menu = base.no_menu
    profile = profile_from_args(args, parser)
    try:
        return args.func(args, profile)
    except DemoError as exc:
        log.error("%s", exc)
        return 2
    except DatabaseError as exc:
        log.error("%s", exc)
        return 3
    except ConfigError as exc:
        log.error("%s", exc)
        return 2
    except FileNotFoundError as exc:
        log.error("falta un fichero: %s", exc)
        return 2


if __name__ == "__main__":
    sys.exit(main())
