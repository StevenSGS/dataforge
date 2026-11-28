#!/usr/bin/env python3
"""Obtain the Pentaho image on demand.

SourceForge no longer distributes Pentaho Data Integration: the only download
left there is a PDF. The maintained path is the community Docker image, so this
script pulls it with whichever engine is available and reports what it found.
"""

from __future__ import annotations

import argparse
import sys

from dataforge.engine.docker import PENTAHO_HOME, PENTAHO_IMAGE, detect, ensure_image, has_image


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Obtiene la imagen de Pentaho Data Integration.")
    parser.add_argument("--engine", choices=["docker", "podman"])
    parser.add_argument("--image", default=PENTAHO_IMAGE)
    parser.add_argument("--check", action="store_true", help="solo comprobar, no descargar")
    args = parser.parse_args(argv)

    engine = detect(args.engine)
    if engine is None:
        print("no hay motor de contenedores en ejecucion", file=sys.stderr)
        return 1

    if has_image(engine, args.image):
        print(f"imagen presente: {args.image}", file=sys.stderr)
        print(args.image)
        return 0
    if args.check:
        print(f"imagen ausente: {args.image}", file=sys.stderr)
        return 1
    if not ensure_image(engine, args.image):
        return 1
    print(f"Pentaho disponible en {PENTAHO_HOME} dentro del contenedor", file=sys.stderr)
    print(args.image)
    return 0


if __name__ == "__main__":
    sys.exit(main())
