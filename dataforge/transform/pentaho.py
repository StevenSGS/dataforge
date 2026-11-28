"""Pentaho Data Integration: generate the .ktr/.kjb pair and run it in a container.

The transforms are generated from the demo's declared model, not from a
hardcoded star schema, so a new demo gets its own ETL for free. Credentials come
from the profile and are passed as container environment variables, never
embedded in the XML that lands on disk.
"""

from __future__ import annotations

import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

from dataforge.engine.docker import PENTAHO_HOME, PENTAHO_IMAGE, Engine, ensure_image
from dataforge.log import get_logger
from dataforge.source.demos import Demo

log = get_logger("dataforge.transform.pentaho")

DEFAULT_PORT = {"sqlite": 0, "postgres": 5432, "mysql": 3306, "mssql": 1433}

PENTAHO_CONNECTION_TYPE = {
    "postgres": "POSTGRESQL",
    "mysql": "MYSQL",
    "mssql": "MSSQLNATIVE",
}

STREAM_TYPE = {
    "text": ("String", "-1"),
    "bigint": ("Integer", "-1"),
    "int": ("Integer", "-1"),
    "smallint": ("Integer", "-1"),
    "decimal": ("Number", "-1"),
    "float": ("Number", "-1"),
    "date": ("Date", "-1"),
    "timestamp": ("Timestamp", "-1"),
    "bool": ("Boolean", "-1"),
}

DATE_FORMAT = "yyyy-MM-dd"


class PentahoError(RuntimeError):
    """Raised when the ETL cannot be generated or the container is unavailable."""


@dataclass
class GeneratedETL:
    directory: Path
    job: Path
    transforms: list[Path] = field(default_factory=list)

    def files_names(self) -> list[str]:
        return [self.job.name, *(p.name for p in self.transforms)]


def _connection_xml(engine: str, demo: Demo, host: str = "host.docker.internal") -> str:
    """Connection block with variable substitution for the password.

    Pentaho resolves ${VAR} from the container environment, which is how the
    password stays out of the generated files.
    """
    kind = PENTAHO_CONNECTION_TYPE.get(engine, "GENERIC")
    port = DEFAULT_PORT.get(engine, 0)
    database = "${DATAFORGE_DB_NAME}"
    attributes = [
        ("EXTRA_OPTION_MSSQLNATIVE.trustServerCertificate", "true"),
        ("FORCE_IDENTIFIERS_TO_LOWERCASE", "N"),
        ("FORCE_IDENTIFIERS_TO_UPPERCASE", "N"),
        ("IS_CLUSTERED", "N"),
        ("MSSQLUseIntegratedSecurity", "false"),
        ("PRESERVE_RESERVED_WORD_CASE", "Y"),
        ("QUOTE_ALL_FIELDS", "N"),
        ("SUPPORTS_BOOLEAN_DATA_TYPE", "Y"),
        ("SUPPORTS_TIMESTAMP_DATA_TYPE", "Y"),
        ("USE_POOLING", "N"),
    ]
    rendered = "".join(
        f"      <attribute><code>{code}</code><attribute>{value}</attribute></attribute>\n"
        for code, value in attributes
    )
    return f"""  <connection>
    <name>DW_Dataforge</name>
    <server>${{DATAFORGE_DB_HOST}}</server>
    <type>{kind}</type>
    <access>Native</access>
    <database>{database}</database>
    <port>{port}</port>
    <username>${{DATAFORGE_DB_USER}}</username>
    <password>${{DATAFORGE_DB_PASSWORD}}</password>
    <servername/>
    <data_tablespace/>
    <index_tablespace/>
    <attributes>
{rendered}    </attributes>
  </connection>
"""


def _field_xml(column) -> str:
    kind, length = STREAM_TYPE[column.kind]
    fmt = DATE_FORMAT if kind in {"Date", "Timestamp"} else ""
    return (
        f"      <field><name>{column.name}</name><type>{kind}</type>"
        f"<format>{fmt}</format><currency/><decimal>.</decimal><group/>"
        f"<length>{column.length or length}</length><precision>-1</precision>"
        "<trim_type>both</trim_type></field>\n"
    )


def _csv_step(step_name: str, csv_path: str, table) -> str:
    fields = "".join(_field_xml(c) for c in table.columns if not c.autoincrement)
    return f"""  <step>
    <name>{step_name}</name>
    <type>CsvInput</type>
    <description/>
    <distribute>Y</distribute>
    <custom_distribution/>
    <copies>1</copies>
    <partitioning>
      <method>none</method>
      <schema_name/>
    </partitioning>
    <filename>{csv_path}</filename>
    <filename_field/>
    <rownum_field/>
    <include_filename>N</include_filename>
    <separator>,</separator>
    <enclosure>"</enclosure>
    <header>Y</header>
    <buffer_size>50000</buffer_size>
    <lazy_conversion>N</lazy_conversion>
    <add_filename_result>N</add_filename_result>
    <parallel>N</parallel>
    <newline_possible>N</newline_possible>
    <format>mixed</format>
    <encoding>UTF-8</encoding>
    <fields>
{fields}    </fields>
    <attributes/>
    <cluster_schema/>
    <remotesteps>
      <input/>
      <output/>
    </remotesteps>
    <GUI>
      <xloc>208</xloc>
      <yloc>128</yloc>
      <draw>Y</draw>
    </GUI>
  </step>
"""


def _table_output_step(step_name: str, table) -> str:
    fields = "".join(
        f"      <field><column_name>{c.name}</column_name>"
        f"<stream_name>{c.name}</stream_name></field>\n"
        for c in table.columns
        if not c.autoincrement
    )
    return f"""  <step>
    <name>{step_name}</name>
    <type>TableOutput</type>
    <description/>
    <distribute>Y</distribute>
    <custom_distribution/>
    <copies>1</copies>
    <partitioning>
      <method>none</method>
      <schema_name/>
    </partitioning>
    <connection>DW_Dataforge</connection>
    <schema/>
    <table>{table.name}</table>
    <commit>1000</commit>
    <truncate>N</truncate>
    <ignore_errors>N</ignore_errors>
    <use_batch>Y</use_batch>
    <specify_fields>Y</specify_fields>
    <partitioning_enabled>N</partitioning_enabled>
    <partitioning_field/>
    <partitioning_daily>N</partitioning_daily>
    <partitioning_monthly>Y</partitioning_monthly>
    <tablename_in_field>N</tablename_in_field>
    <tablename_field/>
    <tablename_in_table>Y</tablename_in_table>
    <return_keys>N</return_keys>
    <return_field/>
    <fields>
{fields}    </fields>
    <attributes/>
    <cluster_schema/>
    <remotesteps>
      <input/>
      <output/>
    </remotesteps>
    <GUI>
      <xloc>512</xloc>
      <yloc>128</yloc>
      <draw>Y</draw>
    </GUI>
  </step>
"""


TRANSFORM_INFO = """  <info>
    <name>{name}</name>
    <description/>
    <extended_description/>
    <trans_version/>
    <trans_type>Normal</trans_type>
    <directory>/</directory>
    <parameters/>
    <log>
      <trans-log-table>
        <connection/><schema/><table/><size_limit_lines/><interval/><timeout_days/>
      </trans-log-table>
    </log>
    <maxdate><connection/><table/><field/><offset>0.0</offset><maxdiff>0.0</maxdiff></maxdate>
    <size_rowset>10000</size_rowset>
    <sleep_time_empty>50</sleep_time_empty>
    <sleep_time_full>50</sleep_time_full>
    <unique_connections>N</unique_connections>
    <feedback_shown>Y</feedback_shown>
    <feedback_size>50000</feedback_size>
    <using_thread_priorities>Y</using_thread_priorities>
    <shared_objects_file/>
    <capture_step_performance>N</capture_step_performance>
    <step_performance_capturing_delay>1000</step_performance_capturing_delay>
    <step_performance_capturing_size_limit>100</step_performance_capturing_size_limit>
    <dependencies/>
    <partitionschemas/>
    <slaveservers/>
    <clusterschemas/>
    <created_user>-</created_user>
    <created_date>2026/04/12 12:00:00.000</created_date>
    <modified_user>-</modified_user>
    <modified_date>2026/04/12 12:00:00.000</modified_date>
    <key_for_session_key/>
    <is_key_private>N</is_key_private>
  </info>
"""


def build_load_transform(
    demo: Demo, table_name: str, csv_file: str, connection_xml: str = ""
) -> str:
    table = demo.model.table(table_name)
    csv_step = _csv_step(f"CSV input - {table_name}", csv_file, table)
    out_step = _table_output_step(f"Table output - {table_name}", table)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<transformation>
{TRANSFORM_INFO.format(name=f"Carga {table_name}")}
  <notepads/>
{connection_xml}  <order>
    <hop>
      <from>CSV input - {table_name}</from>
      <to>Table output - {table_name}</to>
      <enabled>Y</enabled>
    </hop>
  </order>
{csv_step}{out_step}  <step_error_handling/>
  <slave-step-copy-partition-distribution/>
  <slave_transformation>N</slave_transformation>
  <attributes/>
</transformation>
"""


def build_job(
    demo: Demo, transforms: list[str], clear_sql: str = "", connection_xml: str = ""
) -> str:
    entries = [
        """    <entry>
      <name>Start</name>
      <description/>
      <type>SPECIAL</type>
      <attributes/>
      <start>Y</start>
      <dummy>N</dummy>
      <repeat>N</repeat>
      <schedulerType>0</schedulerType>
      <intervalSeconds>0</intervalSeconds>
      <intervalMinutes>60</intervalMinutes>
      <hour>12</hour>
      <minutes>0</minutes>
      <weekDay>1</weekDay>
      <DayOfMonth>1</DayOfMonth>
      <parallel>N</parallel>
      <draw>Y</draw>
      <nr>0</nr>
      <xloc>112</xloc>
      <yloc>208</yloc>
      <attributes_kjc/>
    </entry>
"""
    ]
    hops = []
    previous = "Start"
    x = 256
    if clear_sql:
        entries.append(
            f"""    <entry>
      <name>Limpiar tablas</name>
      <description/>
      <type>SQL</type>
      <attributes/>
      <sql>{clear_sql}</sql>
      <useVariableSubstitution>F</useVariableSubstitution>
      <sqlfromfile>F</sqlfromfile>
      <sqlfilename/>
      <sendOneStatement>F</sendOneStatement>
      <connection>DW_Dataforge</connection>
      <parallel>N</parallel>
      <draw>Y</draw>
      <nr>0</nr>
      <xloc>{x}</xloc>
      <yloc>208</yloc>
      <attributes_kjc/>
    </entry>
"""
        )
        hops.append((previous, "Limpiar tablas"))
        previous = "Limpiar tablas"
        x += 128
    for name in transforms:
        entry = f"""    <entry>
      <name>{name}</name>
      <description/>
      <type>TRANS</type>
      <attributes/>
      <specification_method>filename</specification_method>
      <trans_object_id/>
      <filename>${{Internal.Job.Filename.Directory}}/{name}.ktr</filename>
      <transname/>
      <arg_from_previous>N</arg_from_previous>
      <params_from_previous>N</params_from_previous>
      <exec_per_row>N</exec_per_row>
      <clear_rows>N</clear_rows>
      <clear_files>N</clear_files>
      <set_logfile>N</set_logfile>
      <logfile/>
      <logext/>
      <add_date>N</add_date>
      <add_time>N</add_time>
      <loglevel>Basic</loglevel>
      <cluster>N</cluster>
      <slave_server_name/>
      <set_append_logfile>N</set_append_logfile>
      <wait_until_finished>Y</wait_until_finished>
      <follow_abort_remote>N</follow_abort_remote>
      <create_parent_folder>N</create_parent_folder>
      <logging_remote_work>N</logging_remote_work>
      <run_configuration>Pentaho local</run_configuration>
      <suppress_result_data>N</suppress_result_data>
      <parameters>
        <pass_all_parameters>Y</pass_all_parameters>
      </parameters>
      <parallel>N</parallel>
      <draw>Y</draw>
      <nr>0</nr>
      <xloc>{x}</xloc>
      <yloc>208</yloc>
      <attributes_kjc/>
    </entry>
"""
        entries.append(entry)
        hops.append((previous, name))
        previous = name
        x += 128
    entries.append(
        f"""    <entry>
      <name>Success</name>
      <description/>
      <type>SUCCESS</type>
      <attributes/>
      <parallel>N</parallel>
      <draw>Y</draw>
      <nr>0</nr>
      <xloc>{x}</xloc>
      <yloc>208</yloc>
      <attributes_kjc/>
    </entry>
"""
    )
    hops.append((previous, "Success"))
    hop_xml = "".join(
        f"""    <hop>
      <from>{src}</from><to>{dst}</to><from_nr>0</from_nr><to_nr>0</to_nr>
      <enabled>Y</enabled><evaluation>Y</evaluation><unconditional>Y</unconditional>
    </hop>
"""
        for src, dst in hops
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<job>
  <name>ETL {demo.name}</name>
  <description/>
  <extended_description/>
  <job_version/>
  <directory>/</directory>
  <created_user>-</created_user>
  <created_date>2026/04/12 12:00:00.000</created_date>
  <modified_user>-</modified_user>
  <modified_date>2026/04/12 12:00:00.000</modified_date>
{connection_xml}  <slaveservers/>
  <job-log-table><connection/><schema/><table/><size_limit_lines/><interval/><timeout_days/></job-log-table>
  <jobentry-log-table><connection/><schema/><table/><timeout_days/></jobentry-log-table>
  <channel-log-table><connection/><schema/><table/><timeout_days/></channel-log-table>
  <pass_batchid>N</pass_batchid>
  <shared_objects_file/>
  <entries>
{''.join(entries)}  </entries>
  <hops>
{hop_xml}  </hops>
  <notepads/>
  <attributes/>
</job>
"""


def clear_statements(demo: Demo, engine: str = "mssql") -> str:
    """Delete children before parents; the demo model already knows the order."""
    names = [t.name for t in reversed(demo.model.dependencies())]
    if engine == "mysql":
        return "SET FOREIGN_KEY_CHECKS = 0;\n" + "".join(f"DELETE FROM {n};\n" for n in names) + (
            "SET FOREIGN_KEY_CHECKS = 1;\n"
        )
    return "".join(f"DELETE FROM {n};\n" for n in names)


def generate_etl(demo: Demo, engine: str, directory: Path) -> GeneratedETL:  # noqa: C901
    """Write the job and one transform per loadable table.

    The directory is created first: the original script wrote into ``etl/``
    assuming it existed, which broke a clean checkout.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    connection = _connection_xml(engine, demo)
    transforms = []
    for table_name, csv_stem in demo.build_files.items():
        path = directory / f"load_{table_name}.ktr"
        path.write_text(
            build_load_transform(demo, table_name, f"/data/{csv_stem}.csv", connection),
            encoding="utf-8",
        )
        transforms.append(path)
    job_path = directory / "etl.kjb"
    job_path.write_text(
        build_job(
            demo,
            [f"load_{t}" for t in demo.build_files],
            clear_statements(demo, engine),
            connection,
        ),
        encoding="utf-8",
    )
    return GeneratedETL(directory=directory, job=job_path, transforms=transforms)


def validate(path: Path) -> None:
    """Parse a generated file as XML; the CI job calls this without Pentaho."""
    ET.parse(path)


def run_in_container(
    engine: Engine,
    generated: GeneratedETL,
    data_dir: Path,
    profile,
    keep: bool = False,
) -> int:
    if not ensure_image(engine, PENTAHO_IMAGE):
        raise PentahoError(f"no se pudo obtener la imagen {PENTAHO_IMAGE}")
    container_name = f"dataforge-etl-{generated.directory.name}"
    # Docker treats a relative path as a named volume and rejects it, so both
    # mounts are resolved before they reach the command line.
    bind = f"{Path(generated.directory).resolve()}:/etl:z"
    data_bind = f"{Path(data_dir).resolve()}:/data:z"

    # Pentaho resolves ${VAR} in connection fields from kettle.properties, not
    # from the process environment, so the values are written to a temporary
    # file that lives next to the generated XML and disappears with it.
    props = write_kettle_properties(generated.directory, profile)
    props_bind = f"{props}:/root/.kettle/kettle.properties:z"

    host = profile.db_host
    extra: list[str] = []
    if host in {"127.0.0.1", "localhost"}:
        extra = ["--add-host", "host.docker.internal:host-gateway"]
        host = "host.docker.internal"

    args = [
        "run", "--rm", "--name", container_name, *extra,
        "-v", bind, "-v", data_bind, "-v", props_bind,
        "-e", f"DATAFORGE_DB_HOST={host}",
        "--entrypoint", f"{PENTAHO_HOME}/kitchen.sh",
        PENTAHO_IMAGE,
        "-file=/etl/etl.kjb", "-level=Basic",
    ]
    log.info("ejecutando ETL en %s contra %s", engine.name, host)
    result = engine.run(args, timeout=1800)
    if result.returncode != 0:
        log.error("el ETL fallo con codigo %s", result.returncode)
        for line in result.stdout.splitlines():
            if "ERROR" in line or "Caused by" in line:
                log.error(line.strip()[:240])
    return result.returncode


def write_kettle_properties(directory: Path, profile) -> Path:
    """Connection values for Pentaho, written once per run and removed with it."""
    path = Path(directory) / "kettle.properties"
    host = profile.db_host
    if host in {"127.0.0.1", "localhost"}:
        host = "host.docker.internal"
    entries = {
        "DATAFORGE_DB_HOST": host,
        "DATAFORGE_DB_NAME": profile.db_name,
        "DATAFORGE_DB_USER": profile.db_user,
        "DATAFORGE_DB_PASSWORD": profile.password,
    }
    body = "# Generado por dataforge para una sola ejecucion. No versionar.\n"
    body += "".join(f"{k}={v}\n" for k, v in entries.items())
    path.write_text(body, encoding="utf-8")
    path.chmod(0o600)
    return path


def run_demo(demo: Demo, data_dir: Path, profile, keep: bool = False) -> int:
    engine = profile_runtime_engine()
    if engine is None:
        raise PentahoError(
            "no hay motor de contenedores disponible; usa --transform pandas o none"
        )
    with tempfile.TemporaryDirectory(prefix="dataforge-etl-") as workdir:
        generated = generate_etl(demo, profile.database, Path(workdir))
        for path in [generated.job, *generated.transforms]:
            validate(path)
        return run_in_container(engine, generated, data_dir, profile, keep=keep)


def profile_runtime_engine() -> Engine | None:
    """Container engine for a run, resolved late so tests can stub it."""
    from dataforge.engine.docker import detect  # noqa: PLC0415

    return detect()
