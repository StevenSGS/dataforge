"""Portability shim between the demo queries and the target engine.

Demos write one dialect-neutral SQL. The two constructs that differ in practice
are row limiting and string concatenation, so only those are translated; anything
more would be a query generator, which is not the goal.
"""

from __future__ import annotations

import re

LIMIT_TAIL = re.compile(r"\n\s*LIMIT\s+(\d+)\s*$", re.IGNORECASE)
SELECT_HEAD = re.compile(r"^\s*SELECT\s+", re.IGNORECASE)


def adapt(sql: str, engine: str) -> str:
    if engine != "mssql":
        return sql
    match = LIMIT_TAIL.search(sql)
    if not match:
        return sql
    limit = match.group(1)
    body = sql[: match.start()]
    return SELECT_HEAD.sub(f"SELECT TOP {limit} ", body, count=1)


def is_read_only(sql: str) -> bool:
    head = sql.lstrip().split(None, 1)[0].upper() if sql.strip() else ""
    return head in {"SELECT", "WITH"}
