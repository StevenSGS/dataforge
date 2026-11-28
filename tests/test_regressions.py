"""Regression tests for the three bugs the original repository shipped."""

from __future__ import annotations

from pathlib import Path

import pytest

from dataforge.pipeline import it_infrastructure
from dataforge.source.demos import load_demo
from dataforge.transform.pentaho import generate_etl


def test_etl_generates_into_a_directory_that_does_not_exist_yet(tmp_path: Path):
    """Bug 1: the original wrote into etl/ without creating it."""
    target = tmp_path / "never" / "created"
    assert not target.exists()
    generated = generate_etl(load_demo("ecommerce"), "postgres", target)
    assert generated.job.is_file()
    assert len(generated.transforms) == len(load_demo("ecommerce").build_files)


def test_no_plaintext_password_anywhere_in_the_repository(repo_root: Path):
    """Bug 3: the password was repeated in five files, XML included."""
    needles = ("DWDataforge2026", "Dataforge2026", "DWInfraCore2026", "dataforge_dev'")
    offenders = []
    for path in repo_root.rglob("*"):
        if not path.is_file() or ".git/" in str(path) or "__pycache__" in str(path):
            continue
        if path.parent.name == "tests":
            continue
        if path.suffix not in {".py", ".yml", ".yaml", ".sh", ".bat", ".command", ".toml"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for needle in needles:
            if needle in text:
                offenders.append(f"{path.relative_to(repo_root)}: {needle}")
    assert not offenders, "credenciales en claro: " + ", ".join(offenders)


def test_generated_etl_carries_variable_placeholders(tmp_path: Path):
    generated = generate_etl(load_demo("ecommerce"), "mssql", tmp_path)
    text = generated.job.read_text(encoding="utf-8")
    assert "${DATAFORGE_DB_PASSWORD}" in text
    assert "${DATAFORGE_DB_HOST}" in text
    assert "${DATAFORGE_DB_USER}" in text


def test_launcher_avoids_raw_ansi_escapes(repo_root: Path):
    """Bug 2: raw \\033 sequences broke terminals without colour support."""
    text = (repo_root / "start.sh").read_text(encoding="utf-8")
    assert "\\033" not in text
    assert "\\e[" not in text
    assert "tput" in text
    wrapper = (repo_root / "start.command").read_text(encoding="utf-8")
    assert "start.sh" in wrapper


def test_launcher_never_blocks_without_a_tty(repo_root: Path):
    text = (repo_root / "start.sh").read_text(encoding="utf-8")
    assert "--no-menu" in text
    assert 'if [ -t 0 ]' in text


def test_lfs_pointers_are_refused_as_sources(tmp_path: Path):
    """A clone without git-lfs yields 130-byte pointers; they must not load."""
    for name in it_infrastructure.REQUIRED_SOURCES:
        (tmp_path / name).write_text("Date,Windows\n2024-01,50.0\n", encoding="utf-8")
    (tmp_path / "survey_results_public.csv").write_text(
        "version https://git-lfs.github.com/spec/v1\noid sha256:abc\nsize 100\n",
        encoding="utf-8",
    )
    with pytest.raises(it_infrastructure.SourceMissing) as exc:
        it_infrastructure.check_sources(tmp_path)
    assert "Git LFS" in str(exc.value)


def test_missing_sources_name_the_files(tmp_path: Path):
    with pytest.raises(it_infrastructure.SourceMissing) as exc:
        it_infrastructure.check_sources(tmp_path)
    assert "cve.csv" in str(exc.value)
    assert "fetch_sources" in str(exc.value)


def test_empty_dimension_is_written_as_an_empty_file(tmp_path: Path):
    """Bug 1's sibling: an empty slice used to crash on rows[0]."""
    target = tmp_path / "empty.csv"
    it_infrastructure.write_csv(target, [])
    assert target.read_text(encoding="utf-8") == ""


def test_docker_binds_use_selinux_relabel(repo_root: Path):
    text = (repo_root / "dataforge" / "transform" / "pentaho.py").read_text(encoding="utf-8")
    assert ":z" in text
