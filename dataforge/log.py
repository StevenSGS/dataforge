"""Structured logging to stderr. Stdout stays reserved for documented data."""

from __future__ import annotations

import logging
import sys

_CONFIGURED = False


def get_logger(name: str = "dataforge") -> logging.Logger:
    global _CONFIGURED
    logger = logging.getLogger(name)
    if not _CONFIGURED:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(logging.Formatter("%(message)s"))
        root = logging.getLogger("dataforge")
        root.handlers[:] = [handler]
        root.setLevel(logging.INFO)
        root.propagate = False
        _CONFIGURED = True
    return logger


def set_verbosity(verbose: bool) -> None:
    logging.getLogger("dataforge").setLevel(logging.DEBUG if verbose else logging.INFO)
