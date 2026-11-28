"""Streamlit dashboard, loaded only when the extra is installed.

The app reads the same SQLite file the CLI writes, so the dashboard adds a view
and does not duplicate the pipeline.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path


def build_app(demo_title: str, queries: list[tuple[str, str, str]], db_path: str) -> str:
    """Return the Python source of a Streamlit app for one demo."""
    payload = "\n".join(
        f'    ("{name}", {description!r}, {sql!r}),' for name, description, sql in queries
    )
    return f'''"""Panel de {demo_title}. Generado por Dataforge."""

import sqlite3

import pandas as pd
import streamlit as st

DB_PATH = "{db_path}"
QUERIES = [
{payload}
]


@st.cache_data(ttl=60)
def run(sql: str) -> pd.DataFrame:
    connection = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query(sql, connection)
    finally:
        connection.close()


st.set_page_config(page_title="{demo_title}", layout="wide")
st.title("{demo_title}")
st.caption(f"Base de datos: {{DB_PATH}}")

labels = [name for name, _, _ in QUERIES]
selected = st.sidebar.radio("Consulta", labels)
for name, description, sql in QUERIES:
    if name == selected:
        st.subheader(name)
        st.write(description)
        frame = run(sql)
        st.dataframe(frame, use_container_width=True)
        numeric = frame.select_dtypes("number").columns.tolist()
        if numeric and len(frame) > 1:
            st.bar_chart(frame.set_index(frame.columns[0])[numeric[0]])
        break
'''


def write_app(source: str, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
    return path


def available() -> bool:
    try:
        import streamlit  # noqa: F401, PLC0415
    except ImportError:
        return False
    return True


def connection(path: str | Path) -> sqlite3.Connection:
    return sqlite3.connect(str(path))
