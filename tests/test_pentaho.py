"""Pentaho XML generation, validated with ElementTree and never executed."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from dataforge.source.demos import load_demo
from dataforge.transform.pentaho import (
    PentahoError,
    clear_statements,
    generate_etl,
    run_demo,
    validate,
)


@pytest.fixture
def ecommerce():
    return load_demo("ecommerce")


@pytest.mark.parametrize("engine", ["mssql", "postgres", "mysql"])
def test_generated_files_are_valid_xml(ecommerce, engine, tmp_path: Path):
    generated = generate_etl(ecommerce, engine, tmp_path / "etl")
    for path in [generated.job, *generated.transforms]:
        validate(path)
        root = ET.parse(path).getroot()
        assert root.tag in {"job", "transformation"}


def test_job_references_every_transform(ecommerce, tmp_path: Path):
    generated = generate_etl(ecommerce, "postgres", tmp_path / "etl")
    root = ET.parse(generated.job).getroot()
    names = {entry.findtext("name") for entry in root.iter("entry")}
    for table in ecommerce.build_files:
        assert f"load_{table}" in names


def test_missing_directory_is_created(ecommerce, tmp_path: Path):
    target = tmp_path / "does" / "not" / "exist"
    generated = generate_etl(ecommerce, "postgres", target)
    assert generated.job.is_file()
    assert target.is_dir()


def test_password_never_lands_in_the_xml(ecommerce, tmp_path: Path):
    generated = generate_etl(ecommerce, "mssql", tmp_path / "etl")
    for path in [generated.job, *generated.transforms]:
        text = path.read_text(encoding="utf-8")
        assert "DATAFORGE_DB_PASSWORD" in text
        assert "DWDataforge2026" not in text
        assert "password>dataforge" not in text


def test_connection_type_matches_the_engine(ecommerce, tmp_path: Path):
    expectations = {"mssql": "MSSQLNATIVE", "postgres": "POSTGRESQL", "mysql": "MYSQL"}
    for engine, kind in expectations.items():
        generated = generate_etl(ecommerce, engine, tmp_path / engine)
        text = generated.job.read_text(encoding="utf-8")
        assert f"<type>{kind}</type>" in text


def test_csv_step_declares_every_column(ecommerce, tmp_path: Path):
    generate_etl(ecommerce, "postgres", tmp_path / "etl")
    transform = (tmp_path / "etl" / "load_fact_sales.ktr").read_text(encoding="utf-8")
    root = ET.fromstring(transform)
    csv_step = next(s for s in root.iter("step") if s.findtext("type") == "CsvInput")
    declared = {f.findtext("name") for f in csv_step.iter("field")}
    expected = {
        c.name
        for c in ecommerce.model.table("fact_sales").columns
        if not c.autoincrement
    }
    assert declared == expected


def test_clear_statements_delete_children_first(ecommerce):
    sql = clear_statements(ecommerce, "postgres")
    lines = [line for line in sql.splitlines() if line.startswith("DELETE")]
    assert lines[0].endswith("fact_sales;")
    assert any("dim_region" in line for line in lines)


def test_running_without_an_engine_fails_loudly(ecommerce, tmp_path: Path, monkeypatch):
    import dataforge.transform.pentaho as module

    monkeypatch.setattr(module, "profile_runtime_engine", lambda: None)
    with pytest.raises(PentahoError):
        run_demo(ecommerce, tmp_path, profile=None)


def test_kettle_properties_carry_the_credentials(tmp_path: Path):
    from dataforge.config import Profile
    from dataforge.transform.pentaho import write_kettle_properties

    profile = Profile(database="postgres", db_name="db1", db_user="u1")
    path = write_kettle_properties(tmp_path, profile)
    text = path.read_text(encoding="utf-8")
    assert "DATAFORGE_DB_NAME=db1" in text
    assert "DATAFORGE_DB_USER=u1" in text
    assert path.stat().st_mode & 0o777 == 0o600


def test_kettle_properties_rewrite_loopback_for_the_container(tmp_path: Path):
    from dataforge.config import Profile
    from dataforge.transform.pentaho import write_kettle_properties

    profile = Profile(database="postgres", db_host="127.0.0.1")
    text = write_kettle_properties(tmp_path, profile).read_text(encoding="utf-8")
    assert "DATAFORGE_DB_HOST=host.docker.internal" in text


def test_container_mounts_are_absolute(tmp_path: Path, monkeypatch):
    """Docker reads a relative bind path as a named volume and refuses it."""
    import dataforge.transform.pentaho as module

    captured = {}

    class FakeEngine:
        name = "docker"

        def run(self, args, timeout=0):
            captured["args"] = args

            class R:
                returncode = 0
                stdout = ""
                stderr = ""

            return R()

    monkeypatch.setattr(module, "ensure_image", lambda *a, **k: True)
    from dataforge.config import Profile

    generated = generate_etl(load_demo("ecommerce"), "postgres", tmp_path / "etl")
    module.run_in_container(
        FakeEngine(), generated, Path("relative-data"), Profile(database="postgres")
    )
    binds = [a for a in captured["args"] if ":" in a and a.startswith("/")]
    assert binds and all(b.startswith("/") for b in binds)
    assert "--entrypoint" in captured["args"]
