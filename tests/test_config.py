"""Profile resolution: TOML, environment and explicit overrides."""

from __future__ import annotations

from pathlib import Path

import pytest

from dataforge.config import (
    ConfigError,
    Profile,
    apply_env,
    default_profile,
    load_toml,
)


def test_defaults_are_usable_without_any_file(monkeypatch):
    monkeypatch.delenv("DATAFORGE_CONFIG", raising=False)
    monkeypatch.chdir(Path("/tmp"))
    profile = default_profile()
    assert profile.database == "sqlite"
    assert profile.transform == "none"
    assert "html" in profile.outputs


def test_toml_file_is_read(tmp_path: Path):
    path = tmp_path / "flow.toml"
    path.write_text(
        """
[flow]
demo = "air-quality"
database = "postgres"
transform = "pandas"
outputs = ["html"]
seed = 7

[flow.connection]
host = "db.internal"
port = 6543
database = "analytics"
user = "reader"
""",
        encoding="utf-8",
    )
    profile = load_toml(path)
    assert profile.demo == "air-quality"
    assert profile.database == "postgres"
    assert profile.db_host == "db.internal"
    assert profile.db_port == 6543
    assert profile.seed == 7


def test_environment_overrides_the_file(tmp_path: Path, monkeypatch):
    path = tmp_path / "flow.toml"
    path.write_text('[flow]\ndatabase = "postgres"\n', encoding="utf-8")
    monkeypatch.setenv("DATAFORGE_DATABASE", "mysql")
    monkeypatch.setenv("DATAFORGE_OUTPUTS", "csv,notebook")
    profile = default_profile(path)
    assert profile.database == "mysql"
    assert profile.outputs == ("csv", "notebook")


def test_password_comes_from_the_environment(monkeypatch):
    monkeypatch.setenv("DATAFORGE_DB_PASSWORD", "secret-value")
    assert Profile().password == "secret-value"
    monkeypatch.delenv("DATAFORGE_DB_PASSWORD")
    assert Profile().password == "dataforge_dev"


def test_invalid_choices_are_rejected():
    with pytest.raises(ConfigError):
        Profile(database="sqlserver").validate()
    with pytest.raises(ConfigError):
        Profile(transform="dbt").validate()
    with pytest.raises(ConfigError):
        Profile(outputs=("pdf",)).validate()


def test_table_prefix_is_sanitised():
    assert Profile(table_prefix="stg-1;drop").table_prefix_clean == "stg1drop"


def test_apply_env_without_variables_is_a_noop(monkeypatch):
    for name in ("DATAFORGE_DEMO", "DATAFORGE_DATABASE", "DATAFORGE_OUTPUTS"):
        monkeypatch.delenv(name, raising=False)
    profile = Profile()
    assert apply_env(profile) is profile
