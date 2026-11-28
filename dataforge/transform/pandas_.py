"""Pandas transformation: in-memory alternative to the Pentaho container.

Used when the user asks for ``--transform pandas`` or when no container engine
is available and the demo only needs light reshaping. It reads the generated
CSVs, applies the demo's optional ``transform.py`` hook and writes Parquet or
CSV back for the loader.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

from dataforge.log import get_logger
from dataforge.source.demos import Demo
from dataforge.source.detect import read_rows

log = get_logger("dataforge.transform.pandas")


class PandasMissing(RuntimeError):
    """Raised when pandas is not installed but the profile asks for it."""


def _require_pandas():
    try:
        import pandas as pd  # noqa: PLC0415
    except ImportError as exc:
        raise PandasMissing(
            "la transformacion pandas necesita pandas: pip install 'dataforge[pandas]'"
        ) from exc
    return pd


def profile_table(demo: Demo, data_dir: Path) -> dict[str, dict]:
    """Summarise each generated CSV: rows, columns and their pandas dtype."""
    pd = _require_pandas()
    summary = {}
    for stem in sorted({*demo.build_files.values()}):
        path = data_dir / f"{stem}.csv"
        if not path.is_file():
            continue
        frame = pd.read_csv(path)
        numeric = frame.select_dtypes("number")
        summary[stem] = {
            "rows": int(len(frame)),
            "columns": list(frame.columns),
            "nulls": {c: int(frame[c].isna().sum()) for c in frame.columns},
            "numeric_columns": list(numeric.columns),
        }
    return summary


def apply_hook(demo: Demo, data_dir: Path) -> list[str]:
    """Run the demo's ``transform.py`` if it ships one; returns what it touched."""
    hook = demo.path / "transform.py"
    if not hook.is_file():
        return []
    spec = importlib.util.spec_from_file_location(f"dataforge_transform_{demo.name}", hook)
    if spec is None or spec.loader is None:
        return []
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not hasattr(module, "transform"):
        return []
    result = module.transform(data_dir=Path(data_dir))
    log.info("hook de transformacion aplicado en %s", demo.name)
    return result if isinstance(result, list) else []


def to_parquet(data_dir: Path, target: Path | None = None) -> list[Path]:
    pd = _require_pandas()
    target = target or data_dir
    written = []
    for path in sorted(data_dir.glob("*.csv")):
        frame = pd.read_csv(path)
        out = target / f"{path.stem}.parquet"
        frame.to_parquet(out, index=False)
        written.append(out)
    return written


def describe(demo: Demo, data_dir: Path) -> str:
    """Human-readable summary printed by the CLI on a pandas run."""
    pd = _require_pandas()
    rows = []
    for stem in sorted({*demo.build_files.values()}):
        path = data_dir / f"{stem}.csv"
        if path.is_file():
            rows.append(f"{stem}: {len(pd.read_csv(path))} filas")
    return "\n".join(rows)


def read_table(data_dir: Path, stem: str) -> tuple[list[str], list[dict]]:
    return read_rows(data_dir / f"{stem}.csv")
