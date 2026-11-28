"""Entry point the platform calls for the it-infrastructure demo.

The heavy lifting lives in the package so the same code can be imported by the
tests; this file only adapts the generator signature the platform expects.
"""

from __future__ import annotations

from pathlib import Path

from dataforge.pipeline.it_infrastructure import generate as _generate


def generate(outdir: Path, source_dir: Path | None = None, seed: int = 0) -> dict:
    return _generate(outdir=Path(outdir), source_dir=source_dir, seed=seed)
