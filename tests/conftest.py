"""Shared fixtures: a demo loaded into an in-memory SQLite database."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from dataforge.config import Profile
from dataforge.pipeline.runner import run
from dataforge.source.demos import DEMOS_DIR, list_demos, load_demo


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def demos() -> list[str]:
    return [d.name for d in list_demos()]


@pytest.fixture(scope="session")
def generated(tmp_path_factory) -> Path:
    """Generate every demo's data once; the generators are deterministic."""
    target = tmp_path_factory.mktemp("dataforge-data")
    from dataforge.pipeline.runner import generate_data

    for name in ("ecommerce", "air-quality"):
        demo = load_demo(name)
        generate_data(demo, target / name, None, 20260401)
    return target


@pytest.fixture(scope="session")
def sqlite_db(tmp_path_factory, generated):
    """ecommerce loaded into a real SQLite file, queries ready to run."""
    path = tmp_path_factory.mktemp("db") / "dataforge.db"
    profile = Profile(
        demo="ecommerce",
        database="sqlite",
        transform="none",
        outputs=("csv",),
        db_path=path,
        outdir=path.parent,
    )
    run("ecommerce", profile, data_dir=generated / "ecommerce")
    return path


@pytest.fixture
def demo_root() -> Path:
    return DEMOS_DIR


@pytest.fixture
def cleanup_demo() -> list[Path]:
    created: list[Path] = []
    yield created
    for path in created:
        shutil.rmtree(path, ignore_errors=True)
