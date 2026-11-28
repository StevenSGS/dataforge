# dataforge

[![CI](https://github.com/StevenSGS/dataforge/actions/workflows/ci.yml/badge.svg)](https://github.com/StevenSGS/dataforge/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776ab.svg)](pyproject.toml)

[Español](README.md) · **English**

A local data-analysis platform where the flow is chosen, not imposed.

Every run answers four questions: which data, which database engine, which
transformation, which output. The answers combine freely, and the same command
serves a bundled demo or a CSV from anywhere.

| Decision | Options |
|---|---|
| Data | three bundled demos, or an own CSV, JSON or Parquet file |
| Engine | SQLite, PostgreSQL, MySQL/MariaDB, SQL Server |
| Transformation | none, pandas, Pentaho Data Integration |
| Output | CSV, HTML report, notebook, dashboard |

Nothing leaves the machine: no deployment, no cloud, no external service.

![Included demo catalogue](docs/screenshots/01-demos.png)

```console
$ ./start.sh --demo ecommerce --database sqlite --outputs csv,html
flujo: demo=ecommerce motor=sqlite transform=none salidas=csv,html
generando datos de ecommerce en output/data/ecommerce
datos generados: 54400 filas
creando esquema ecommerce: 8 tablas en sqlite
cargando stg_orders desde stg_orders.csv (50000 filas)
cargando fact_sales desde fact_sales.csv (50000 filas)
cargadas 104767 filas en 8 tablas
salida: output/csv/Ventas por categoria y trimestre.csv
salida: output/dataforge_ecommerce.html
ecommerce: 104767 filas en sqlite
```

## Getting started

Only Python 3.11 or newer is required. Containers are optional: SQLite needs
none, and the tool checks whether an engine is already running before asking for
a download.

Without a terminal, double-click:

| File | System |
|---|---|
| `start.sh` | Linux and BSD |
| `start.command` | macOS |
| `start.bat` | Windows |

All three open a menu when a terminal is attached and run with the defaults when
there is none, which is what a double click from a file manager gives. None of
them waits for an answer nobody is going to type.

From a terminal:

```sh
git clone https://github.com/StevenSGS/dataforge.git
cd dataforge
./start.sh
```

| Command | Effect |
|---|---|
| `./start.sh` | Interactive menu with a terminal; default flow without one |
| `./start.sh --demo air-quality --database sqlite` | One specific flow, no questions |
| `./start.sh --check` | Container engine, images and available demos |
| `./start.sh --outputs csv,html,notebook` | Several outputs in one pass |
| `./start.sh --table-prefix stg_` | Prefix for every created table |
| `./start.sh ingest datos/ventas.csv` | Load an own file: infer types and create the table |

The CLI exposes the same flags as the configuration file and the environment,
with this precedence: defaults, `dataforge.toml`, `DATAFORGE_*` variables, flags.

| Variable | Effect |
|---|---|
| `DATAFORGE_DEMO` | Demo to run |
| `DATAFORGE_DATABASE` | Target engine |
| `DATAFORGE_TRANSFORM` | Transformation tool |
| `DATAFORGE_OUTPUTS` | Comma-separated output list |
| `DATAFORGE_DB_HOST`, `DATAFORGE_DB_PORT` | Server and port |
| `DATAFORGE_DB_NAME`, `DATAFORGE_DB_USER` | Database and user |
| `DATAFORGE_DB_PASSWORD` | Password, never in the repository |

Own data, with no demo involved:

```console
$ ./start.sh ingest ventas.csv --database sqlite --db-path ventas.db
cargando ventas.csv en ventas (3 filas)
ventas  3 filas  5 columnas
  id                               bigint   NULL
  ciudad                           text     NULL
  importe                          text     NULL
  fecha                            date     NULL
  activo                           bool     NULL
```

Accepts CSV, TSV, JSON and Parquet, one file or a whole directory. Delimiter,
encoding and column type are inferred from the content, and a column that is not
unanimously numeric stays text: a forced cast loses data silently.

The full example profile lives in `dataforge.example.toml`. A copy at
`~/.config/dataforge/config.toml` applies to any working directory.

## Demos

| Demo | What it shows |
|---|---|
| `ecommerce` | Star schema over 50,000 fictional orders, with four business dimensions |
| `air-quality` | Daily time series per city and pollutant, with a seasonal cycle |
| `it-infrastructure` | Operating-system adoption, vulnerabilities and resource telemetry, with a Power BI report |

The first two generate their data from a fixed seed, with nothing downloaded. The
third uses public sources, and its CSVs are fetched separately:

```sh
python3 scripts/fetch_sources.py --demo it-infrastructure
```


![Self-contained HTML report, no JavaScript](docs/screenshots/02-report.png)
## Architecture

```
dataforge/
├── cli.py                  interactive menu and flags
├── config.py               TOML profiles, environment and flags
├── engine/
│   ├── docker.py           engine and image detection
│   ├── database.py         one adapter per engine
│   ├── schema.py           shared model and per-dialect DDL
│   └── queries.py          the little that differs between dialects
├── pipeline/
│   ├── runner.py           generation, schema, load and counting
│   └── it_infrastructure.py  the original warehouse, now one demo of three
├── source/
│   ├── detect.py           encoding, delimiter and types
│   ├── load.py             CSV to typed rows
│   └── demos.py            catalogue read from the manifests
├── transform/
│   ├── pentaho.py          generates and runs .ktr/.kjb in a container
│   └── pandas_.py          profiling and in-memory hooks
└── output/
    ├── csv.py
    ├── html.py             self-contained report, no CDN
    ├── notebook.py         runnable .ipynb
    └── dashboard.py        Streamlit, optional
```

| Decision | Reason |
|---|---|
| Engine-neutral table model | One manifest yields DDL for four engines; a new demo touches no code |
| SQLite as the reference | Tests run without a container, so CI does not depend on Docker |
| Dependencies in extras | The core uses only the standard library; pandas, drivers and Streamlit are opt-in |
| Credentials as variables | The Pentaho XML carries `${DATAFORGE_DB_PASSWORD}`, never the value |
| No CDN in the report | The file opens from a folder with no network and looks the same |
| Deterministic generators | Fixed seed: the same commit produces the same bytes |

### Adding a demo

A demo is a directory with a manifest. There is no registry to update.

```
demos/my-demo/
├── manifest.toml     metadata, tables and the file behind each table
├── generate.py       optional, with the signature generate(outdir, source_dir, seed)
├── queries/          one .sql file per query, with a name and description header
└── README.md         optional
```

The manifest declares tables once; the DDL for all four engines is derived from
them. The demo appears in the menu and in `--list-demos` as soon as the manifest
exists.

## Engine and transformation

The container engine is detected, not assumed: it is checked for a response and
not merely for a binary, so a Docker installed but stopped does not win over a
working Podman.

| Engine | Image | Container |
|---|---|---|
| SQLite | none | no |
| PostgreSQL | `postgres:17-alpine` | `dataforge_postgres` |
| MySQL/MariaDB | `mariadb:11` | `dataforge_mysql` |
| SQL Server | `mssql/server:2022-latest` | `dataforge_mssql` |

Pentaho runs in the community image `basisti/pentaho-pdi`, which carries PDI 9 in
`/opt/data-integration`. SourceForge no longer distributes Pentaho, so the image
is the only practical path:

```sh
python3 scripts/fetch_pentaho.py
```

The ETL is generated in a temporary directory, validated as XML and executed in
the container with the data mounted at `/data`. It is removed afterwards.

![Analytical results and declared coverage](docs/screenshots/03-results.png)

## Tests

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
pytest
```

The suite needs no Docker. It covers dimensional modelling, type detection,
per-engine DDL, the Pentaho XML parsed with `ElementTree`, the outputs and the
analytic queries against SQLite, asserting that they return rows.

```console
$ pytest
........................................................................ [ 91%]
.......                                                                  [100%]
```

CI runs on `debian:stable-slim` and `alpine:latest`, never with Ubuntu as the
base image, and adds a job that generates and validates the Pentaho XML without
running it.

`scripts/compact_history.sh` flattens the history: the 449 MB of vendored Pentaho
and the old CSVs are still inside `.git` even though the tree no longer has them.
Without `--apply` it only reports.

## Compatibility

| Platform | Status |
|---|---|
| Linux | Yes |
| macOS | Yes |
| Windows | Yes, with Python 3.11 or newer |
| WSL | Yes |

| Piece | Needed for |
|---|---|
| Python 3.11+ | everything |
| Docker or Podman | server engines and Pentaho |
| `pandas` | in-memory transformation and notebook |
| `pyarrow` | Parquet input and output |
| `streamlit` | dashboard |

## License

MIT — see [LICENSE](LICENSE). The `ecommerce` and `air-quality` demos are
fictional data generated by this repository.
