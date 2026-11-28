"""CLI behaviour: no TTY must never hang, and flags must win over defaults."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest

from dataforge import cli
from dataforge.config import Profile


def test_help_exits_zero(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--help"])
    assert exit_info.value.code == 0
    assert "demos" in capsys.readouterr().out


def test_version_is_printed(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])
    assert exit_info.value.code == 0
    assert "dataforge" in capsys.readouterr().out


def test_list_demos_prints_every_demo(capsys):
    assert cli.main(["demos"]) == 0
    output = capsys.readouterr().out
    assert "ecommerce" in output
    assert "air-quality" in output
    assert "it-infrastructure" in output


def test_list_queries(capsys):
    assert cli.main(["queries", "--demo", "ecommerce"]) == 0
    output = capsys.readouterr().out
    assert output.count("\n") >= 4


def test_run_without_tty_does_not_prompt(tmp_path: Path, monkeypatch):
    """Stdin replaced by a non-tty stream; the menu must not be attempted."""
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    outdir = tmp_path / "out"
    code = cli.main(
        [
            "run",
            "--demo",
            "ecommerce",
            "--database",
            "sqlite",
            "--outputs",
            "csv",
            "--outdir",
            str(outdir),
            "--db-path",
            str(outdir / "db.sqlite"),
        ]
    )
    assert code == 0
    assert (outdir / "db.sqlite").is_file()
    assert list((outdir / "csv").glob("*.csv"))


def test_demo_needing_source_fails_cleanly(tmp_path: Path, monkeypatch):
    """Isolated: no state directory and no ./source, so nothing is discovered."""
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("DATAFORGE_SOURCES", raising=False)
    monkeypatch.chdir(tmp_path)
    code = cli.main(
        [
            "run",
            "--demo",
            "it-infrastructure",
            "--database",
            "sqlite",
            "--outdir",
            str(tmp_path / "out"),
            "--no-menu",
        ]
    )
    assert code == 2


def test_pentaho_with_sqlite_is_rejected(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    code = cli.main(
        [
            "run",
            "--demo",
            "ecommerce",
            "--database",
            "sqlite",
            "--transform",
            "pentaho",
            "--outdir",
            str(tmp_path),
            "--no-menu",
        ]
    )
    assert code == 2


def test_unknown_database_is_refused(capsys):
    with pytest.raises(SystemExit):
        cli.main(["run", "--database", "oracle"])


def test_check_reports_the_environment(capsys):
    assert cli.main(["check"]) == 0
    output = capsys.readouterr().out
    assert "motor de contenedores" in output
    assert "demos:" in output


def test_environment_variable_beats_default(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("DATAFORGE_DEMO", "air-quality")
    monkeypatch.setenv("DATAFORGE_DATABASE", "sqlite")
    monkeypatch.setenv("DATAFORGE_OUTDIR", str(tmp_path / "env"))
    monkeypatch.setenv("DATAFORGE_DB_PATH", str(tmp_path / "env" / "e.db"))
    monkeypatch.setattr(sys, "stdin", io.StringIO(""))
    code = cli.main(["run", "--outputs", "csv", "--no-menu"])
    assert code == 0
    assert (tmp_path / "env" / "e.db").is_file()


def test_profile_from_args_keeps_defaults_for_unset_flags(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("DATAFORGE_CONFIG", raising=False)
    parser = cli.build_parser()
    args = parser.parse_args(["run", "--demo", "ecommerce"])
    profile = cli.profile_from_args(args, parser)
    assert isinstance(profile, Profile)
    assert profile.demo == "ecommerce"
    assert profile.database == "sqlite"
