"""Flow profiles: the four choices that define a run.

A profile answers: which data, which database, which transformation, which
outputs. It can come from a TOML file, from environment variables or from CLI
flags, in that order of increasing precedence.
"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field, replace
from pathlib import Path

DATABASES = ("sqlite", "postgres", "mysql", "mssql")
TRANSFORMS = ("none", "pandas", "pentaho")
OUTPUTS = ("csv", "html", "notebook", "dashboard")

DEFAULT_DB_PASSWORD = "dataforge_dev"


def default_source_dir(demo_name: str) -> Path:
    """Where downloaded sources are looked for before giving up.

    A download writes here, so ``fetch_sources.py`` followed by a run needs no
    flags in between.
    """
    return state_dir() / "sources" / demo_name


def source_candidates(demo_name: str) -> list[Path]:
    """Search order: environment, per-user state, then the working directory."""
    candidates: list[Path] = []
    override = os.environ.get("DATAFORGE_SOURCES")
    if override:
        candidates.append(Path(override).expanduser() / demo_name)
        candidates.append(Path(override).expanduser())
    candidates.append(default_source_dir(demo_name))
    candidates.append(Path("source"))
    candidates.append(Path("sources") / demo_name)
    return candidates


DATA_SUFFIXES = {".csv", ".tsv", ".json", ".parquet", ".pq", ".txt"}


def has_data(directory: Path) -> bool:
    """A directory with only a .gitkeep placeholder is not a source."""
    return any(p.is_file() and p.suffix.lower() in DATA_SUFFIXES for p in directory.iterdir())


def find_source_dir(demo_name: str) -> Path | None:
    for candidate in source_candidates(demo_name):
        if candidate.is_dir() and has_data(candidate):
            return candidate.resolve()
    return None


def config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "dataforge"


def state_dir() -> Path:
    base = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state"
    return Path(base) / "dataforge"


def user_config_file() -> Path:
    return config_dir() / "config.toml"


class ConfigError(ValueError):
    """Raised when a profile field is not one of the supported choices."""


@dataclass
class Profile:
    demo: str = "ecommerce"
    source: Path | None = None
    database: str = "sqlite"
    transform: str = "none"
    outputs: tuple[str, ...] = ("csv", "html")
    outdir: Path = Path("output")
    db_path: Path = Path("output/dataforge.db")
    db_host: str = "127.0.0.1"
    db_port: int | None = None
    db_name: str = "dataforge"
    db_user: str = "dataforge"
    db_password: str | None = None
    table_prefix: str = ""
    seed: int = 20260401
    keep_container: bool = False
    extras: dict = field(default_factory=dict)

    def validate(self) -> Profile:
        if self.database not in DATABASES:
            raise ConfigError(f"motor no soportado: {self.database} (usa {', '.join(DATABASES)})")
        if self.transform not in TRANSFORMS:
            raise ConfigError(
                f"transformacion no soportada: {self.transform} (usa {', '.join(TRANSFORMS)})"
            )
        for out in self.outputs:
            if out not in OUTPUTS:
                raise ConfigError(f"salida no soportada: {out} (usa {', '.join(OUTPUTS)})")
        return self

    @property
    def password(self) -> str:
        return self.db_password or os.environ.get("DATAFORGE_DB_PASSWORD") or DEFAULT_DB_PASSWORD

    @property
    def table_prefix_clean(self) -> str:
        return "".join(c for c in self.table_prefix if c.isalnum() or c == "_")

    def with_overrides(self, **kwargs) -> Profile:
        clean = {k: v for k, v in kwargs.items() if v is not None}
        return replace(self, **clean)

    def to_toml_dict(self) -> dict:
        data = {
            "demo": self.demo,
            "database": self.database,
            "transform": self.transform,
            "outputs": list(self.outputs),
            "outdir": str(self.outdir),
            "seed": self.seed,
            "table_prefix": self.table_prefix,
        }
        if self.source is not None:
            data["source"] = str(self.source)
        if self.database == "sqlite":
            data["db_path"] = str(self.db_path)
        else:
            data["connection"] = {
                "host": self.db_host,
                "port": self.db_port,
                "database": self.db_name,
                "user": self.db_user,
            }
        return data


def load_toml(path: Path) -> Profile:
    with path.open("rb") as handle:
        raw = tomllib.load(handle)
    flow = raw.get("flow", raw)
    outputs = flow.get("outputs", ["csv", "html"])
    conn = flow.get("connection", {})
    return Profile(
        demo=flow.get("demo", "ecommerce"),
        source=Path(flow["source"]) if flow.get("source") else None,
        database=flow.get("database", "sqlite"),
        transform=flow.get("transform", "none"),
        outputs=tuple(outputs),
        outdir=Path(flow.get("outdir", "output")),
        db_path=Path(flow.get("db_path", "output/dataforge.db")),
        db_host=conn.get("host", "127.0.0.1"),
        db_port=conn.get("port"),
        db_name=conn.get("database", "dataforge"),
        db_user=conn.get("user", "dataforge"),
        seed=int(flow.get("seed", 20260401)),
        table_prefix=flow.get("table_prefix", ""),
    )


_ENV_MAP = {
    "DATAFORGE_DEMO": ("demo", str),
    "DATAFORGE_SOURCE": ("source", Path),
    "DATAFORGE_DATABASE": ("database", str),
    "DATAFORGE_TRANSFORM": ("transform", str),
    "DATAFORGE_OUTDIR": ("outdir", Path),
    "DATAFORGE_DB_PATH": ("db_path", Path),
    "DATAFORGE_DB_HOST": ("db_host", str),
    "DATAFORGE_DB_PORT": ("db_port", int),
    "DATAFORGE_DB_NAME": ("db_name", str),
    "DATAFORGE_DB_USER": ("db_user", str),
    "DATAFORGE_SEED": ("seed", int),
}


def apply_env(profile: Profile) -> Profile:
    changes = {}
    for env_name, (attr, cast) in _ENV_MAP.items():
        raw = os.environ.get(env_name)
        if raw:
            changes[attr] = cast(raw)
    outputs = os.environ.get("DATAFORGE_OUTPUTS")
    if outputs:
        changes["outputs"] = tuple(o.strip() for o in outputs.split(",") if o.strip())
    return profile.with_overrides(**changes) if changes else profile


def default_profile(config_file: Path | None = None) -> Profile:
    if config_file is None:
        env_file = os.environ.get("DATAFORGE_CONFIG")
        candidates = []
        if env_file:
            candidates.append(Path(env_file))
        candidates += [Path("dataforge.toml"), user_config_file()]
        config_file = next((p for p in candidates if p.is_file()), None)
    profile = load_toml(config_file) if config_file else Profile()
    return apply_env(profile).validate()
