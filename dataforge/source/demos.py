"""Demo catalog: metadata, schema model, generator and analytic queries.

A demo lives in ``demos/<name>/`` and is described by ``manifest.toml``. Nothing
about a demo is hardcoded in the package, so adding one means dropping a
directory with a manifest in place.
"""

from __future__ import annotations

import importlib.util
import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from dataforge.engine.schema import Column, Model, Table


def _demos_dir() -> Path:
    """Locate the demo catalogue without assuming a layout.

    A checkout keeps ``demos/`` beside the package; an installed wheel ships it
    inside. The environment wins over both so a user can point at their own.
    """
    override = os.environ.get("DATAFORGE_DEMOS")
    if override:
        return Path(override).expanduser()
    candidates = [
        Path(__file__).resolve().parent / "demos",
        Path(__file__).resolve().parents[2] / "demos",
        Path.cwd() / "demos",
    ]
    for candidate in candidates:
        if candidate.is_dir():
            return candidate
    return candidates[1]


DEMOS_DIR = _demos_dir()


class DemoError(RuntimeError):
    """Raised when a demo cannot be found or its manifest is malformed."""


@dataclass
class Query:
    name: str
    description: str
    sql: str


@dataclass
class Demo:
    name: str
    title: str
    description: str
    origin: str
    license: str
    model: Model
    path: Path
    generator: Path | None = None
    queries: list[Query] = field(default_factory=list)
    build_files: dict[str, str] = field(default_factory=dict)
    final_tables: list[str] = field(default_factory=list)
    rows_hint: str = ""
    download_hint: str = ""
    requires_source: bool = False

    @property
    def staging_table(self) -> str:
        return next(iter(self.build_files), "")

    @property
    def table_names(self) -> list[str]:
        return [t.name for t in self.model.tables]


def _column_from_toml(raw: dict) -> Column:
    references = raw.get("references")
    return Column(
        name=str(raw["name"]),
        type=str(raw.get("type", "text")),
        nullable=bool(raw.get("nullable", True)),
        primary_key=bool(raw.get("primary_key", False)),
        autoincrement=bool(raw.get("autoincrement", False)),
        unique=bool(raw.get("unique", False)),
        references=(str(references[0]), str(references[1])) if references else None,
        default=raw.get("default"),
        precision=int(raw.get("precision", 18)),
        scale=int(raw.get("scale", 4)),
        length=int(raw["length"]) if "length" in raw else None,
    )


def _parse_queries(directory: Path) -> list[Query]:
    queries: list[Query] = []
    if not directory.is_dir():
        return queries
    for path in sorted(directory.glob("*.sql")):
        text = path.read_text(encoding="utf-8")
        header: dict[str, str] = {}
        body: list[str] = []
        in_header = True
        for line in text.splitlines():
            stripped = line.strip()
            if in_header and stripped.startswith("--"):
                key, _, value = stripped[2:].partition(":")
                if value:
                    header[key.strip().lower()] = value.strip()
                continue
            if in_header and not stripped:
                continue
            in_header = False
            body.append(line)
        sql = "\n".join(body).strip()
        if not sql:
            continue
        queries.append(
            Query(
                name=header.get("name", path.stem),
                description=header.get("description", path.stem.replace("-", " ")),
                sql=sql,
            )
        )
    return queries


def load_demo(name: str, root: Path | None = None) -> Demo:
    base = (root or DEMOS_DIR) / name
    manifest_path = base / "manifest.toml"
    if not manifest_path.is_file():
        raise DemoError(f"demo inexistente: {name} (no hay {manifest_path})")
    with manifest_path.open("rb") as handle:
        raw = tomllib.load(handle)
    meta = raw.get("demo", raw)

    tables: list[Table] = []
    for tbl in raw.get("tables", []):
        columns = [_column_from_toml(col) for col in tbl.get("columns", [])]
        if not columns:
            raise DemoError(f"{name}/{tbl.get('name')} sin columnas")
        tables.append(
            Table(
                name=str(tbl["name"]),
                columns=columns,
                unique_sets=[tuple(u) for u in tbl.get("unique_sets", [])],
            )
        )
    if not tables:
        raise DemoError(f"{name} no declara tablas")

    build_files = {
        str(table): str(stem) for table, stem in (raw.get("files") or {}).items()
    }
    missing = [t for t in build_files if t not in {tbl.name for tbl in tables}]
    if missing:
        raise DemoError(f"{name}: los ficheros apuntan a tablas inexistentes: {missing}")

    final_tables = [str(t) for t in raw.get("final_tables", [])]
    if not final_tables:
        final_tables = [t.name for t in tables]

    return Demo(
        name=str(meta.get("name", name)),
        title=str(meta.get("title", name)),
        description=str(meta.get("description", "")),
        origin=str(meta.get("origin", "")),
        license=str(meta.get("license", "MIT")),
        model=Model(tables=tables),
        path=base,
        generator=base / meta["generator"] if meta.get("generator") else None,
        queries=_parse_queries(base / "queries"),
        build_files=build_files,
        final_tables=final_tables,
        rows_hint=str(meta.get("rows_hint", "")),
        download_hint=str(meta.get("download_hint", "")),
        requires_source=bool(meta.get("requires_source", False)),
    )


def list_demos(root: Path | None = None) -> list[Demo]:
    base = root or DEMOS_DIR
    demos: list[Demo] = []
    if not base.is_dir():
        return demos
    for child in sorted(base.iterdir()):
        if (child / "manifest.toml").is_file():
            try:
                demos.append(load_demo(child.name, base))
            except DemoError:
                continue
    return demos


def run_generator(demo: Demo, outdir: Path, source_dir: Path | None = None, seed: int = 0) -> dict:
    """Execute the demo generator and return what it reports.

    The generator is a plain Python file inside the demo directory that receives
    ``outdir``, ``source_dir`` and ``seed``. Loading it by path keeps the package
    free of demo-specific imports.
    """
    if demo.generator is None or not demo.generator.is_file():
        raise DemoError(f"la demo {demo.name} no trae generador")
    outdir.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location(f"dataforge_demo_{demo.name}", demo.generator)
    if spec is None or spec.loader is None:
        raise DemoError(f"no se pudo cargar el generador de {demo.name}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "generate"):
        raise DemoError(f"el generador de {demo.name} no define generate()")
    result = module.generate(outdir=Path(outdir), source_dir=source_dir, seed=seed)
    return result if isinstance(result, dict) else {"tables": [], "rows": 0}
