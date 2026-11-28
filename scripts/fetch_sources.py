#!/usr/bin/env python3
"""Download the it-infrastructure raw sources from the public media endpoint.

Kept out of the repository on purpose: 175 MB of CSVs is a weight a portfolio
clone should not carry. The URLs point at the media endpoint, which returns real
content instead of the Git LFS pointer a plain raw URL would give.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dataforge.config import default_source_dir  # noqa: E402

MEDIA_TEMPLATE = "https://media.githubusercontent.com/media/{owner}/{repo}/main/source/"

# The CSVs live in this repository's own Git LFS store under the name it had when
# they were committed. Renaming the repository on GitHub does not rewrite that
# path, so every plausible name is tried before giving up. Override with
# --base-url or DATAFORGE_SOURCE_BASE when cloning a fork.
DEFAULT_OWNER = "StevenSGS"
REPO_NAMES = ("dataforge", "InfraCore")

BASE = os.environ.get("DATAFORGE_SOURCE_BASE") or ""

PROBE = "os_worldwide.csv"


def candidate_bases(explicit: str | None = None) -> list[str]:
    if explicit:
        return [explicit]
    if BASE:
        return [BASE]
    return [MEDIA_TEMPLATE.format(owner=DEFAULT_OWNER, repo=name) for name in REPO_NAMES]


def resolve_base(candidates: list[str]) -> str:
    """First base that actually serves the probe file."""
    if len(candidates) == 1:
        return candidates[0]
    for base in candidates:
        try:
            with urllib.request.urlopen(f"{base}{PROBE}", timeout=30):
                return base
        except OSError:
            continue
    return candidates[0]

SOURCES = {
    "it-infrastructure": {
        "os_worldwide.csv": "os_worldwide.csv",
        "os_combined-ww-monthly-202502-202602.csv": "os_combined-ww-monthly-202502-202602.csv",
        "Resource_utilization.csv": "Resource_utilization.csv",
        "cve.csv": "cve.csv",
        "survey_results_public.csv": "survey_results_public.csv",
    }
}


def human(size: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def fetch(url: str, target: Path, force: bool = False) -> Path:
    if target.is_file() and not force:
        print(f"presente  {target}  ({human(target.stat().st_size)})", file=sys.stderr)
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(target.suffix + ".part")
    with urllib.request.urlopen(url, timeout=120) as response, partial.open("wb") as handle:
        shutil.copyfileobj(response, handle)
    partial.replace(target)
    print(f"descargado {target}  ({human(target.stat().st_size)})", file=sys.stderr)
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Descarga los CSV de origen de una demo.")
    parser.add_argument("--demo", default="it-infrastructure")
    parser.add_argument(
        "--outdir",
        type=Path,
        default=None,
        help="destino; por defecto, la ruta que el runner consulta solo",
    )
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--base-url", default=None, help="raiz alternativa de los CSV")
    args = parser.parse_args(argv)
    outdir = args.outdir or default_source_dir(args.demo)

    files = SOURCES.get(args.demo)
    if files is None:
        print(f"la demo {args.demo} genera sus datos; no hay nada que descargar", file=sys.stderr)
        return 0

    base = resolve_base(candidate_bases(args.base_url))
    print(f"origen     {base}", file=sys.stderr)
    for remote, local in files.items():
        fetch(f"{base}{remote}", outdir / local, force=args.force)
    print(str(outdir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
