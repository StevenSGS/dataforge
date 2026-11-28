# dataforge

[![CI](https://github.com/StevenSGS/dataforge/actions/workflows/ci.yml/badge.svg)](https://github.com/StevenSGS/dataforge/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.11%2B-3776ab.svg)](pyproject.toml)

**Español** · [English](README.en.md)

Plataforma local de análisis de datos donde el flujo se elige, no se impone.

Cada ejecución responde a cuatro preguntas: qué datos, en qué motor, con qué
transformación y en qué formato de salida. Las respuestas se combinan de forma
libre, y el mismo comando sirve para una demo incluida o para un CSV propio.

| Decisión | Opciones |
|---|---|
| Datos | tres demos incluidas, o un CSV, JSON o Parquet propio |
| Motor | SQLite, PostgreSQL, MySQL/MariaDB, SQL Server |
| Transformación | ninguna, pandas, Pentaho Data Integration |
| Salida | CSV, informe HTML, notebook, dashboard |

Nada sale de la máquina: no hay despliegue, ni nube, ni servicio externo.

![Catálogo de demos incluidas](docs/screenshots/01-demos.png)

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

## Arranque

Solo requiere Python 3.11 o superior. Los contenedores son opcionales: SQLite no
necesita ninguno, y la herramienta detecta si ya existe un motor en marcha antes
de pedir una descarga.

Sin terminal, con doble clic:

| Fichero | Sistema |
|---|---|
| `start.sh` | Linux y BSD |
| `start.command` | macOS |
| `start.bat` | Windows |

Los tres abren un menú cuando hay terminal y arrancan con los valores por defecto
cuando no lo hay, que es lo que ocurre al hacer doble clic desde el gestor de
archivos. Ninguno se queda esperando una respuesta que nadie va a escribir.

Desde una terminal:

```sh
git clone https://github.com/StevenSGS/dataforge.git
cd dataforge
./start.sh
```

| Comando | Efecto |
|---|---|
| `./start.sh` | Menú interactivo si hay terminal; flujo por defecto si no |
| `./start.sh --demo air-quality --database sqlite` | Un flujo concreto, sin preguntas |
| `./start.sh --check` | Motor de contenedores, imágenes y demos disponibles |
| `./start.sh --outputs csv,html,notebook` | Varias salidas en una sola pasada |
| `./start.sh --table-prefix stg_` | Prefijo para todas las tablas creadas |
| `./start.sh ingest datos/ventas.csv` | Cargar un fichero propio: deduce tipos y crea la tabla |

El CLI expone los mismos flags que la configuración y las variables de entorno,
con esta precedencia: valores por defecto, `dataforge.toml`, variables
`DATAFORGE_*`, flags.

| Variable | Efecto |
|---|---|
| `DATAFORGE_DEMO` | Demo a ejecutar |
| `DATAFORGE_DATABASE` | Motor de destino |
| `DATAFORGE_TRANSFORM` | Herramienta de transformación |
| `DATAFORGE_OUTPUTS` | Lista de salidas separadas por comas |
| `DATAFORGE_DB_HOST`, `DATAFORGE_DB_PORT` | Servidor y puerto |
| `DATAFORGE_DB_NAME`, `DATAFORGE_DB_USER` | Base y usuario |
| `DATAFORGE_DB_PASSWORD` | Contraseña, nunca en el repositorio |

Datos propios, sin demo de por medio:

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

Acepta CSV, TSV, JSON y Parquet, un fichero o un directorio entero. El
delimitador, la codificación y el tipo de cada columna se deducen del contenido,
y una columna que no es numérica de forma unánime se queda como texto: una
conversión forzada pierde datos en silencio.

El perfil completo de ejemplo está en `dataforge.example.toml`. Una copia en
`~/.config/dataforge/config.toml` se aplica a cualquier directorio de trabajo.

## Demos

| Demo | Qué muestra |
|---|---|
| `ecommerce` | Esquema estrella de 50.000 pedidos ficticios, con cuatro dimensiones de negocio |
| `air-quality` | Series temporales diarias por ciudad y contaminante, con ciclo estacional |
| `it-infrastructure` | Adopción de sistemas operativos, vulnerabilidades y telemetría de recursos, con panel de Power BI |

Las dos primeras generan sus datos con una semilla fija, sin descargar nada. La
tercera usa fuentes públicas y sus CSV se obtienen aparte:

```sh
python3 scripts/fetch_sources.py --demo it-infrastructure
```

![Informe HTML autocontenido, sin JavaScript](docs/screenshots/02-report.png)


## Arquitectura

```
dataforge/
├── cli.py                  menú interactivo y flags
├── config.py               perfiles TOML, entorno y flags
├── engine/
│   ├── docker.py           detección de motor y de imágenes
│   ├── database.py         adaptadores por motor
│   ├── schema.py           modelo común y DDL por dialecto
│   └── queries.py          lo poco que cambia entre dialectos
├── pipeline/
│   ├── runner.py           generación, esquema, carga y conteo
│   └── it_infrastructure.py  el DW original, ahora como una demo más
├── source/
│   ├── detect.py           encoding, delimitador y tipos
│   ├── load.py             CSV a filas tipadas
│   └── demos.py            catálogo leído de los manifiestos
├── transform/
│   ├── pentaho.py          genera y ejecuta .ktr/.kjb en contenedor
│   └── pandas_.py          perfilado y ganchos en memoria
└── output/
    ├── csv.py
    ├── html.py             informe autocontenido, sin CDN
    ├── notebook.py         .ipynb ejecutable
    └── dashboard.py        Streamlit, opcional
```

| Decisión | Motivo |
|---|---|
| Modelo de tablas neutral | El mismo manifiesto produce DDL para cuatro motores; añadir una demo no toca el código |
| SQLite como referencia | Los tests corren sin contenedor, así que la CI no depende de Docker |
| Dependencias en extras | El núcleo solo usa la biblioteca estándar; pandas, drivers y Streamlit se instalan si se piden |
| Credenciales por variable | El XML de Pentaho lleva `${DATAFORGE_DB_PASSWORD}`, nunca el valor |
| Sin CDN en el informe | El fichero abre desde una carpeta sin red y se ve igual |
| Generadores deterministas | Semilla fija: el mismo commit produce los mismos bytes |

### Añadir una demo

Una demo es un directorio con un manifiesto. No hay registro que actualizar.

```
demos/mi-demo/
├── manifest.toml     metadatos, tablas y ficheros de cada tabla
├── generate.py       opcional, con la firma generate(outdir, source_dir, seed)
├── queries/          una consulta por fichero .sql, con cabecera de nombre y descripción
└── README.md         opcional
```

El manifiesto declara las tablas una sola vez; el DDL para los cuatro motores se
deriva de ahí. La demo aparece en el menú y en `--list-demos` en cuanto el
manifiesto existe.

## Motor y transformación

El motor de contenedores se detecta, no se asume: se comprueba que responde y no
solo que el binario existe, de modo que un Docker instalado pero parado no gana a
un Podman que funciona.

| Motor | Imagen | Contenedor |
|---|---|---|
| SQLite | ninguna | no |
| PostgreSQL | `postgres:17-alpine` | `dataforge_postgres` |
| MySQL/MariaDB | `mariadb:11` | `dataforge_mysql` |
| SQL Server | `mssql/server:2022-latest` | `dataforge_mssql` |

Pentaho se ejecuta en la imagen comunitaria `basisti/pentaho-pdi`, que trae PDI 9
completo en `/opt/data-integration`. SourceForge ya no distribuye Pentaho, así que
la imagen es la única vía práctica:

```sh
python3 scripts/fetch_pentaho.py
```

El ETL se genera en un directorio temporal, se valida como XML y se ejecuta en el
contenedor con los datos montados en `/data`. Al terminar se borra.

![Resultados analíticos y cobertura declarada](docs/screenshots/03-results.png)

## Pruebas

```sh
python3 -m venv .venv && . .venv/bin/activate
pip install -e '.[dev]'
pytest
```

La suite no necesita Docker. Cubre el modelado dimensional, la detección de tipos,
el DDL por motor, el XML de Pentaho validado con `ElementTree`, las salidas y las
consultas analíticas contra SQLite, con la comprobación de que devuelven filas.

```console
$ pytest
........................................................................ [ 91%]
.......                                                                  [100%]
```

La CI corre en `debian:stable-slim` y `alpine:latest`, nunca sobre Ubuntu como
base, y añade un job que genera y valida el XML de Pentaho sin ejecutarlo.

`scripts/compact_history.sh` aplana el historial: los 449 MB de Pentaho
vendorizado y los CSV antiguos siguen en `.git` aunque ya no estén en el árbol.
Sin `--apply` solo informa.

## Compatibilidad

| Plataforma | Estado |
|---|---|
| Linux | Sí |
| macOS | Sí |
| Windows | Sí, con Python 3.11 o superior |
| WSL | Sí |

| Pieza | Necesaria para |
|---|---|
| Python 3.11+ | todo |
| Docker o Podman | motores de servidor y Pentaho |
| `pandas` | transformación en memoria y notebook |
| `pyarrow` | entrada y salida Parquet |
| `streamlit` | dashboard |

## Licencia

MIT — ver [LICENSE](LICENSE). Las demos `ecommerce` y `air-quality` son datos
ficticios generados por el propio repositorio.
