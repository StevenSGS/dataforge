"""Input sniffing: encoding, delimiter, column types for arbitrary user files.

Everything a user drops in a folder goes through here before a single table is
created. Type inference is deliberately conservative: a column that is not
unanimously numeric stays text, because a wrong cast loses data silently.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from dataforge.engine.schema import Column, Model, Table

csv.field_size_limit(10_000_000)

ENCODINGS = ("utf-8-sig", "utf-8", "latin-1")
DELIMITERS = (",", ";", "\t", "|")
SAMPLE_ROWS = 500
NULL_LIKE = {"", "na", "n/a", "null", "none", "nan", "-"}

DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y", "%Y%m%d")
TIMESTAMP_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%dT%H:%M:%S.%f",
)


class SourceError(RuntimeError):
    """Raised when a file cannot be read as tabular data."""


@dataclass
class ColumnProfile:
    name: str
    type: str
    nulls: int = 0
    samples: list[str] = field(default_factory=list)


@dataclass
class SourceProfile:
    path: Path
    kind: str
    encoding: str
    delimiter: str | None
    columns: list[ColumnProfile]
    sampled_rows: int

    @property
    def names(self) -> list[str]:
        return [c.name for c in self.columns]


def _read_text(path: Path) -> tuple[str, str]:
    for encoding in ENCODINGS:
        try:
            return path.read_text(encoding=encoding), encoding
        except UnicodeDecodeError:
            continue
    raise SourceError(f"no se pudo decodificar {path.name} con {', '.join(ENCODINGS)}")


def _detect_delimiter(header_line: str) -> str:
    counts = {d: header_line.count(d) for d in DELIMITERS}
    best = max(counts, key=lambda d: counts[d])
    if counts[best] == 0:
        return ","
    return best


def _is_null(value: str) -> bool:
    return value.strip().lower() in NULL_LIKE


def _parse_int(value: str) -> bool:
    try:
        int(value)
        return True
    except ValueError:
        return False


def _parse_float(value: str) -> bool:
    try:
        float(value)
        return True
    except ValueError:
        return False


def _parse_bool(value: str) -> bool:
    return value.strip().lower() in {"true", "false", "si", "no", "yes", "0", "1"}


def _parse_date(value: str) -> bool:
    token = value.strip()
    if len(token) < 8:
        return False
    for fmt in DATE_FORMATS:
        try:
            datetime.strptime(token, fmt)
            return True
        except ValueError:
            continue
    return False


def _parse_timestamp(value: str) -> bool:
    token = value.strip()
    if " " not in token and "T" not in token:
        return False
    for fmt in TIMESTAMP_FORMATS:
        try:
            datetime.strptime(token, fmt)
            return True
        except ValueError:
            continue
    return False


def infer_column_type(values: list[str]) -> str:
    """Infer from all non-null samples; the narrowest truthful type wins."""
    clean = [v for v in values if not _is_null(v)]
    if not clean:
        return "text"
    if all(_parse_timestamp(v) for v in clean):
        return "timestamp"
    if all(_parse_date(v) for v in clean):
        return "date"
    if all(_parse_int(v) for v in clean):
        return "bigint"
    if all(_parse_float(v) for v in clean):
        return "decimal"
    if all(_parse_bool(v) for v in clean):
        return "bool"
    return "text"


def profile_csv(path: Path) -> SourceProfile:
    text, encoding = _read_text(path)
    first_line = text.split("\n", 1)[0]
    delimiter = _detect_delimiter(first_line)
    rows = list(csv.reader(text.splitlines(), delimiter=delimiter))
    if not rows:
        raise SourceError(f"{path.name} esta vacio")
    header = [h.strip() for h in rows[0]]
    body = rows[1 : SAMPLE_ROWS + 1]
    columns = []
    for index, name in enumerate(header):
        values = [r[index] if index < len(r) else "" for r in body]
        nulls = sum(1 for v in values if _is_null(v))
        columns.append(
            ColumnProfile(
                name=name or f"column_{index + 1}",
                type=infer_column_type(values),
                nulls=nulls,
                samples=[v for v in values if not _is_null(v)][:3],
            )
        )
    return SourceProfile(
        path=path,
        kind="csv",
        encoding=encoding,
        delimiter=delimiter,
        columns=columns,
        sampled_rows=len(body),
    )


def profile_json(path: Path) -> SourceProfile:
    text, encoding = _read_text(path)
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SourceError(f"{path.name} no es JSON valido: {exc.msg}") from exc
    if isinstance(payload, dict) and "records" in payload:
        payload = payload["records"]
    if not isinstance(payload, list) or not payload:
        raise SourceError(f"{path.name} debe contener una lista de objetos")
    first = payload[0]
    if not isinstance(first, dict):
        raise SourceError(f"{path.name} debe contener objetos, no escalares")
    keys = list(first.keys())
    columns = []
    for key in keys:
        values = [str(item.get(key, "")) for item in payload[:SAMPLE_ROWS] if key in item]
        columns.append(
            ColumnProfile(
                name=key,
                type=infer_column_type(values),
                nulls=sum(1 for v in values if _is_null(v)),
                samples=[v for v in values if not _is_null(v)][:3],
            )
        )
    return SourceProfile(
        path=path,
        kind="json",
        encoding=encoding,
        delimiter=None,
        columns=columns,
        sampled_rows=min(len(payload), SAMPLE_ROWS),
    )


def profile_parquet(path: Path) -> SourceProfile:
    try:
        import pyarrow.parquet as pq  # noqa: PLC0415
    except ImportError as exc:
        raise SourceError("Parquet necesita pyarrow: pip install 'dataforge[parquet]'") from exc
    meta = pq.read_schema(path)
    mapping = {"int64": "bigint", "int32": "bigint", "double": "decimal", "float": "decimal",
               "bool": "bool", "date32[day]": "date", "timestamp[us]": "timestamp"}
    columns = [
        ColumnProfile(name=f.name, type=mapping.get(str(f.type), "text"))
        for f in meta
    ]
    return SourceProfile(
        path=path,
        kind="parquet",
        encoding="binary",
        delimiter=None,
        columns=columns,
        sampled_rows=0,
    )


def sniff(path: Path) -> SourceProfile:
    suffix = path.suffix.lower()
    if suffix in {".csv", ".tsv", ".txt"}:
        return profile_csv(path)
    if suffix == ".json":
        return profile_json(path)
    if suffix in {".parquet", ".pq"}:
        return profile_parquet(path)
    raise SourceError(f"formato no soportado: {suffix or path.name}")


def read_csv_rows(path: Path, delimiter: str | None = None) -> tuple[list[str], list[dict]]:
    text, _ = _read_text(path)
    sep = delimiter or _detect_delimiter(text.split("\n", 1)[0])
    reader = csv.DictReader(text.splitlines(), delimiter=sep)
    rows = [{k.strip(): v for k, v in row.items() if k is not None} for row in reader]
    return [h.strip() for h in (reader.fieldnames or [])], rows


def read_json_rows(path: Path) -> tuple[list[str], list[dict]]:
    text, _ = _read_text(path)
    payload = json.loads(text)
    if isinstance(payload, dict) and "records" in payload:
        payload = payload["records"]
    if not payload:
        return [], []
    columns = list(payload[0].keys())
    return columns, [{k: item.get(k) for k in columns} for item in payload]


def read_parquet_rows(path: Path) -> tuple[list[str], list[dict]]:
    try:
        import pyarrow.parquet as pq  # noqa: PLC0415
    except ImportError as exc:
        raise SourceError("Parquet necesita pyarrow: pip install 'dataforge[parquet]'") from exc
    table = pq.read_table(path)
    columns = list(table.column_names)
    return columns, table.to_pylist()


def read_rows(path: Path) -> tuple[list[str], list[dict]]:
    suffix = path.suffix.lower()
    if suffix == ".json":
        return read_json_rows(path)
    if suffix in {".parquet", ".pq"}:
        return read_parquet_rows(path)
    return read_csv_rows(path)


def _coerce(value, kind: str):
    if value is None:
        return None
    text = str(value).strip()
    if text == "" or text.lower() in NULL_LIKE:
        return None
    if kind in {"bigint", "int", "smallint"}:
        try:
            return int(float(text))
        except ValueError:
            return None
    if kind in {"decimal", "float"}:
        try:
            return float(text)
        except ValueError:
            return None
    if kind == "bool":
        return 1 if text.lower() in {"true", "si", "yes", "1"} else 0
    return text


def model_from_rows(
    table_name: str,
    columns: list[str],
    rows: list[dict],
    types: dict[str, str] | None = None,
    primary_key: str | None = None,
) -> Model:
    """Turn an arbitrary file into a one-table model with inferred types."""
    sample = rows[:SAMPLE_ROWS]
    declared: list[Column] = []
    for name in columns:
        values = [str(r.get(name, "")) for r in sample if r.get(name) is not None]
        kind = (types or {}).get(name) or infer_column_type(values)
        declared.append(
            Column(
                name=name,
                type=kind,
                primary_key=(name == primary_key),
                autoincrement=False,
                length=255 if kind == "text" else None,
            )
        )
    return Model(tables=[Table(name=table_name, columns=declared)])


def coerce_rows(columns: list[str], rows: list[dict], model: Model) -> list[tuple]:
    table = model.tables[0]
    kinds = {c.name: c.kind for c in table.columns}
    return [tuple(_coerce(row.get(name), kinds.get(name, "text")) for name in columns) for row in rows]


def parse_scalar(value: str):
    """Best-effort literal parsing, used when a query parameter has no type hint."""
    for parser in (int, float):
        try:
            return parser(value)
        except (TypeError, ValueError):
            continue
    if _parse_date(value):
        return value
    return value


def today() -> date:
    return datetime.now().date()
