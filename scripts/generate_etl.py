#!/usr/bin/env python3
"""Compatibility wrapper for the original ETL generator.

Writes the Pentaho files for the it-infrastructure demo into ``--outdir``. The
directory is created first, which is what the original script assumed without
ensuring it.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dataforge.source.demos import load_demo  # noqa: E402
from dataforge.transform.pentaho import generate_etl, validate  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Genera el job y las transformaciones de Pentaho.")
    parser.add_argument("--demo", default="it-infrastructure")
    parser.add_argument("--database", default="mssql",
                        choices=["postgres", "mysql", "mssql"])
    parser.add_argument("--outdir", type=Path, default=root / "etl")
    args = parser.parse_args(argv)

    demo = load_demo(args.demo)
    generated = generate_etl(demo, args.database, args.outdir)
    for path in [generated.job, *generated.transforms]:
        validate(path)
    print(f"{len(generated.transforms) + 1} archivos generados en {generated.directory}")
    for name in generated.files_names():
        print(f"  {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
