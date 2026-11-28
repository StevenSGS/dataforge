#!/usr/bin/env python3
"""Compatibility wrapper for the original dataset script.

The logic now lives in ``dataforge.pipeline.it_infrastructure``. This file stays
so an existing habit (``python3 scripts/build_dw_datasets.py``) keeps working.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dataforge.pipeline.it_infrastructure import generate  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Genera los datasets del DW de Dataforge.")
    parser.add_argument("--source", type=Path, default=root / "source")
    parser.add_argument("--outdir", type=Path, default=root / "dataset")
    args = parser.parse_args(argv)

    summary = generate(outdir=args.outdir, source_dir=args.source, seed=0)
    print("Datasets generados correctamente.")
    print(f"  Historico: {summary['history_rows']} filas")
    print(f"  Actual:    {summary['current_rows']} filas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
