"""Notebook output: a valid .ipynb that reruns the analysis on its own.

The notebook carries the queries and the connection settings, so it stays
runnable after the report is written. Cells are plain nbformat 4 with no
attachments and no outputs, which is what makes it diff-friendly.
"""

from __future__ import annotations

import json
from pathlib import Path


def _code(source: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source.strip("\n").splitlines(keepends=True),
    }


def _markdown(source: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": source.strip("\n").splitlines(keepends=True),
    }


def build_notebook(
    title: str,
    description: str,
    engine: str,
    queries: list[tuple[str, str, str]],
    sqlite_path: str = "dataforge.db",
) -> dict:
    setup = (
        "import sqlite3\n"
        "import pandas as pd\n\n"
        "pd.set_option('display.max_rows', 100)\n"
        "pd.set_option('display.width', 140)\n\n"
        f"connection = sqlite3.connect('{sqlite_path}')"
        if engine == "sqlite"
        else "import pandas as pd\n\n"
        "pd.set_option('display.max_rows', 100)\n"
        "connection = None  # sustituir por el driver del motor elegido"
    )
    cells = [
        _markdown(f"# {title}\n\n{description.strip()}\n\nMotor: `{engine}`."),
        _code(setup),
    ]
    for name, description_line, sql in queries:
        cells.append(_markdown(f"## {name}\n\n{description_line}"))
        cells.append(
            _code(
                "query = \"\"\"\n"
                f"{sql.strip()}\n"
                "\"\"\"\n\n"
                "pd.read_sql_query(query, connection)"
            )
        )
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.11"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def write_notebook(notebook: dict, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(notebook, indent=1, ensure_ascii=False), encoding="utf-8")
    return path
