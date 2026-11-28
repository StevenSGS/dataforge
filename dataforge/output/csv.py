"""CSV output: one file per query, header included, values written as text."""

from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path

from dataforge.engine.database import ResultSet


def format_value(value) -> str:
    """Same text for the same number whichever engine produced it.

    MySQL returns ``Decimal`` and SQLite returns ``float``, so a plain cast
    wrote ``1585155.70`` from one and ``1585155.7`` from the other. Sums are
    rounded to two decimals and trailing zeros trimmed, which keeps money exact
    and still avoids the float noise of a raw repr.
    """
    if value is None:
        return ""
    if isinstance(value, Decimal):
        text = f"{value:.2f}" if value.as_tuple().exponent < -2 else str(value)
        return text.rstrip("0").rstrip(".") if "." in text else text
    if isinstance(value, float):
        text = f"{value:.2f}"
        return text.rstrip("0").rstrip(".") if "." in text else text
    return str(value)


def write_csv(result: ResultSet, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(result.columns)
        for row in result.rows:
            writer.writerow([format_value(v) for v in row])
    return path


def write_all(results: dict[str, ResultSet], directory: Path) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    written = []
    for name, result in results.items():
        if result.empty and not result.columns:
            continue
        written.append(write_csv(result, directory / f"{name}.csv"))
    return written
