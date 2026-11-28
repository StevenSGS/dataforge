"""Self-contained HTML report.

No CDN, no external stylesheet, no remote script: the file opens from a folder
with no network and looks the same. Charts are drawn as inline SVG from the
query results, so nothing needs JavaScript either.
"""

from __future__ import annotations

import html
from datetime import datetime
from pathlib import Path

from dataforge.engine.database import ResultSet

CSS = """
:root {
  --bg: #0f1115;
  --surface: #171a21;
  --surface-2: #1e222b;
  --line: #2a2f3a;
  --text: #e6e8ee;
  --muted: #9aa3b2;
  --accent: #5eead4;
  --accent-2: #a78bfa;
  --warn: #fbbf24;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  padding: 40px 24px 72px;
  background: var(--bg);
  color: var(--text);
  font: 15px/1.55 -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
}
main { max-width: 1080px; margin: 0 auto; }
header { border-bottom: 1px solid var(--line); padding-bottom: 20px; margin-bottom: 32px; }
h1 { margin: 0 0 6px; font-size: 26px; letter-spacing: -0.3px; }
h2 { margin: 40px 0 6px; font-size: 18px; }
h3 { margin: 0 0 10px; font-size: 15px; color: var(--muted); font-weight: 600; }
p.lead { margin: 0; color: var(--muted); }
.meta { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 16px; }
.chip {
  background: var(--surface-2); border: 1px solid var(--line);
  border-radius: 999px; padding: 4px 12px; font-size: 12px; color: var(--muted);
}
.chip b { color: var(--text); font-weight: 600; }
.query { background: var(--surface); border: 1px solid var(--line); border-radius: 12px; padding: 20px; margin: 18px 0; }
.query .desc { color: var(--muted); font-size: 13px; margin: 0 0 14px; }
.scroll { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 13px; }
th, td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--line); white-space: nowrap; }
th { color: var(--muted); font-weight: 600; text-transform: uppercase; font-size: 11px; letter-spacing: 0.6px; }
tbody tr:hover { background: var(--surface-2); }
td.num { text-align: right; font-variant-numeric: tabular-nums; }
.empty { color: var(--warn); font-size: 13px; }
.chart { margin: 18px 0 6px; }
.bar-label { fill: var(--muted); font-size: 11px; }
.bar-value { fill: var(--text); font-size: 11px; }
footer { margin-top: 56px; border-top: 1px solid var(--line); padding-top: 18px; color: var(--muted); font-size: 12px; }
@media (prefers-color-scheme: light) {
  :root {
    --bg: #ffffff; --surface: #f7f8fa; --surface-2: #eef0f4; --line: #dfe3ea;
    --text: #1a1d24; --muted: #5c6573; --accent: #0d9488; --accent-2: #7c3aed; --warn: #b45309;
  }
}
"""


def _escape(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        text = f"{value:,.2f}" if abs(value) >= 0.01 or value == 0 else f"{value:.4g}"
        return html.escape(text)
    return html.escape(str(value))


def _column_names(result: ResultSet) -> list[str]:
    return [c.replace("_", " ").capitalize() for c in result.columns]


def _numeric_columns(result: ResultSet) -> set[int]:
    numeric: set[int] = set()
    for index in range(len(result.columns)):
        values = [row[index] for row in result.rows[:50] if row[index] is not None]
        if values and all(isinstance(v, (int, float)) for v in values):
            numeric.add(index)
    return numeric


def render_table(result: ResultSet, limit: int = 60) -> str:
    if not result.rows:
        return '<p class="empty">Sin filas: la consulta no devolvio resultados.</p>'
    numeric = _numeric_columns(result)
    head = "".join(f"<th>{html.escape(_column_names(result)[i])}</th>" for i in range(len(result.columns)))
    body = []
    for row in result.rows[:limit]:
        cells = []
        for index, value in enumerate(row):
            cls = ' class="num"' if index in numeric else ""
            cells.append(f"<td{cls}>{_escape(value)}</td>")
        body.append(f"<tr>{''.join(cells)}</tr>")
    note = ""
    if len(result.rows) > limit:
        note = f'<p class="desc">Mostrando {limit} de {len(result.rows)} filas.</p>'
    return (
        '<div class="scroll"><table><thead><tr>'
        f"{head}</tr></thead><tbody>{''.join(body)}</tbody></table></div>{note}"
    )


def render_bars(result: ResultSet, width: int = 820) -> str:
    """Horizontal bars from the first text column and the last numeric column."""
    if not result.rows:
        return ""
    numeric = sorted(_numeric_columns(result))
    if not numeric:
        return ""
    value_index = numeric[-1]
    label_index = 0 if 0 not in numeric else -1
    if label_index == -1:
        return ""
    top = result.rows[:12]
    labels = [str(r[label_index])[:28] for r in top]
    values = [float(r[value_index] or 0) for r in top]
    peak = max(values) if values else 1.0
    peak = peak if peak > 0 else 1.0
    bar_h, gap, left = 22, 10, 170
    height = len(top) * (bar_h + gap) + 10
    parts = [f'<svg class="chart" viewBox="0 0 {width} {height}" width="100%" height="{height}">']
    for index, (label, value) in enumerate(zip(labels, values, strict=True)):
        y = index * (bar_h + gap) + 4
        bar_w = max(2.0, (abs(value) / peak) * (width - left - 90))
        parts.append(
            f'<text class="bar-label" x="0" y="{y + 15}">{html.escape(label)}</text>'
            f'<rect x="{left}" y="{y}" width="{bar_w:.1f}" height="{bar_h}" rx="4" '
            f'fill="var(--accent)" opacity="{0.9 - index * 0.05:.2f}"/>'
            f'<text class="bar-value" x="{left + bar_w + 8:.1f}" y="{y + 15}">'
            f"{_escape(value)}</text>"
        )
    parts.append("</svg>")
    return "".join(parts)


def build_report(
    demo_title: str,
    demo_description: str,
    engine: str,
    tables: dict[str, int],
    sections: list[tuple[str, str, ResultSet]],
    subtitle: str = "",
) -> str:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    chips = [f'<span class="chip">Motor <b>{html.escape(engine)}</b></span>']
    for name, count in tables.items():
        chips.append(
            f'<span class="chip">{html.escape(name)} <b>{count:,}</b></span>'.replace(",", ".")
        )
    blocks = []
    for title, description, result in sections:
        blocks.append(
            f'<section class="query"><h3>{html.escape(title)}</h3>'
            f'<p class="desc">{html.escape(description)}</p>'
            f"{render_bars(result)}{render_table(result)}</section>"
        )
    lead = html.escape(demo_description.strip()) or "Informe generado por Dataforge."
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(demo_title)} - Dataforge</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
<h1>{html.escape(demo_title)}</h1>
<p class="lead">{lead}</p>
<div class="meta">{''.join(chips)}</div>
</header>
{''.join(blocks)}
<footer>Generado por Dataforge el {stamp}. {html.escape(subtitle)}</footer>
</main>
</body>
</html>
"""


def write_report(content: str, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path
