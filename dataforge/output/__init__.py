"""Output subpackage: CSV, self-contained HTML, notebook and optional dashboard."""

from dataforge.output.csv import write_all as write_csv_all
from dataforge.output.html import build_report, write_report
from dataforge.output.notebook import build_notebook, write_notebook

__all__ = [
    "build_notebook",
    "build_report",
    "write_csv_all",
    "write_notebook",
    "write_report",
]
