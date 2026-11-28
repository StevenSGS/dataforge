"""Generators: determinism, exact row counts and manifest consistency."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from dataforge.source.demos import DEMOS_DIR, list_demos, load_demo, run_generator

FAST_DEMOS = ["ecommerce", "air-quality"]


def _digest(directory: Path) -> str:
    hasher = hashlib.sha256()
    for path in sorted(directory.glob("*.csv")):
        hasher.update(path.name.encode())
        hasher.update(path.read_bytes())
    return hasher.hexdigest()


@pytest.mark.parametrize("name", FAST_DEMOS)
def test_generator_is_deterministic(name, tmp_path: Path):
    demo = load_demo(name)
    run_generator(demo, tmp_path / "a", seed=20260401)
    run_generator(demo, tmp_path / "b", seed=20260401)
    assert _digest(tmp_path / "a") == _digest(tmp_path / "b")


@pytest.mark.parametrize("name", FAST_DEMOS)
def test_generator_writes_every_declared_file(name, tmp_path: Path):
    demo = load_demo(name)
    run_generator(demo, tmp_path, seed=20260401)
    for table, stem in demo.build_files.items():
        path = tmp_path / f"{stem}.csv"
        assert path.is_file(), f"{name}: falta {path.name} para {table}"
        assert len(path.read_text(encoding="utf-8").splitlines()) > 1


def test_ecommerce_has_fifty_thousand_orders(tmp_path: Path):
    demo = load_demo("ecommerce")
    run_generator(demo, tmp_path, seed=20260401)
    lines = (tmp_path / "stg_orders.csv").read_text(encoding="utf-8").splitlines()
    assert len(lines) - 1 == 50_000


def test_air_quality_row_count_matches_dimensions(tmp_path: Path):
    demo = load_demo("air-quality")
    summary = run_generator(demo, tmp_path, seed=20260401)
    dates = len((tmp_path / "dim_date.csv").read_text(encoding="utf-8").splitlines()) - 1
    cities = summary["counts"]["cities"]
    pollutants = summary["counts"]["pollutants"]
    readings = summary["counts"]["readings"]
    assert readings == dates * cities * pollutants


def test_changing_the_seed_changes_the_data(tmp_path: Path):
    demo = load_demo("ecommerce")
    run_generator(demo, tmp_path / "one", seed=1)
    run_generator(demo, tmp_path / "two", seed=2)
    assert _digest(tmp_path / "one") != _digest(tmp_path / "two")


def test_every_demo_declares_queries():
    for demo in list_demos(DEMOS_DIR):
        assert demo.queries, f"{demo.name} no trae consultas"
        assert len(demo.queries) >= 4, f"{demo.name} tiene menos de cuatro consultas"


def test_manifest_metadata_is_present():
    for demo in list_demos(DEMOS_DIR):
        assert demo.title, f"{demo.name} sin titulo"
        assert demo.description, f"{demo.name} sin descripcion"
        assert demo.license, f"{demo.name} sin licencia"


def test_demo_without_generator_reports_it(tmp_path: Path):
    from dataforge.source.demos import DemoError

    demo = load_demo("ecommerce")
    demo.generator = None
    with pytest.raises(DemoError):
        run_generator(demo, tmp_path)


def test_it_infrastructure_requires_source(tmp_path: Path):
    demo = load_demo("it-infrastructure")
    assert demo.requires_source
    assert demo.download_hint


def test_load_demo_rejects_unknown_name():
    from dataforge.source.demos import DemoError

    with pytest.raises(DemoError):
        load_demo("does-not-exist")


def test_demos_dir_is_resolvable_from_an_installed_package(tmp_path: Path, monkeypatch):
    """A wheel must ship the catalogue, otherwise --list-demos comes back empty."""
    from dataforge.source import demos as module

    monkeypatch.setenv("DATAFORGE_DEMOS", str(tmp_path / "custom"))
    assert module._demos_dir() == tmp_path / "custom"


def test_package_metadata_declares_the_demos_bundle():
    from pathlib import Path

    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    text = pyproject.read_text(encoding="utf-8")
    assert "force-include" in text
    assert "dataforge/source/demos" in text
