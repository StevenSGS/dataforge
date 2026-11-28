"""Source discovery: a download must be usable without repeating the path."""

from __future__ import annotations

from pathlib import Path

from dataforge.config import (
    default_source_dir,
    find_source_dir,
    source_candidates,
    state_dir,
)


def test_state_dir_honours_xdg(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path))
    assert state_dir() == tmp_path / "dataforge"
    assert default_source_dir("demo") == tmp_path / "dataforge" / "sources" / "demo"


def test_candidates_end_with_the_working_directory(monkeypatch, tmp_path: Path):
    monkeypatch.delenv("DATAFORGE_SOURCES", raising=False)
    monkeypatch.chdir(tmp_path)
    candidates = source_candidates("it-infrastructure")
    assert Path("source") in candidates
    assert candidates[-1] == Path("sources") / "it-infrastructure"


def test_environment_override_comes_first(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("DATAFORGE_SOURCES", str(tmp_path / "shared"))
    first = source_candidates("it-infrastructure")[0]
    assert first == tmp_path / "shared" / "it-infrastructure"


def test_find_source_dir_picks_the_first_populated(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("DATAFORGE_SOURCES", raising=False)
    monkeypatch.chdir(tmp_path)
    populated = tmp_path / "source"
    populated.mkdir()
    (populated / "cve.csv").write_text("pub_date,summary\n", encoding="utf-8")
    assert find_source_dir("it-infrastructure") == populated


def test_empty_directory_is_not_a_source(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("DATAFORGE_SOURCES", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "source").mkdir()
    assert find_source_dir("it-infrastructure") is None


def test_fetch_defaults_to_the_discovered_location(monkeypatch, tmp_path: Path):
    """fetch_sources.py without --outdir must write where the runner looks."""
    import importlib.util

    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    script = Path(__file__).resolve().parents[1] / "scripts" / "fetch_sources.py"
    spec = importlib.util.spec_from_file_location("fetch_sources_probe", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    calls = []

    def fake_fetch(url, target, force=False):
        calls.append(target)
        return target

    module.fetch = fake_fetch
    code = module.main(["--demo", "it-infrastructure"])
    assert code == 0
    expected_root = default_source_dir("it-infrastructure")
    assert calls and all(expected_root in target.parents or target.parent == expected_root
                         for target in calls)


def test_explicit_source_wins_over_discovery(monkeypatch, tmp_path: Path):
    from dataforge.cli import resolve_source
    from dataforge.source.demos import load_demo

    demo = load_demo("it-infrastructure")
    explicit = tmp_path / "mine"
    assert resolve_source(demo, explicit) == explicit


def test_demo_without_sources_returns_none(monkeypatch, tmp_path: Path):
    from dataforge.cli import resolve_source
    from dataforge.source.demos import load_demo

    monkeypatch.chdir(tmp_path)
    demo = load_demo("ecommerce")
    assert resolve_source(demo, None) is None


def test_missing_sources_report_every_searched_path(monkeypatch, tmp_path: Path, caplog):
    from dataforge.cli import main

    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.delenv("DATAFORGE_SOURCES", raising=False)
    monkeypatch.chdir(tmp_path)
    code = main(
        [
            "run",
            "--demo",
            "it-infrastructure",
            "--database",
            "sqlite",
            "--no-menu",
            "--outdir",
            str(tmp_path / "out"),
        ]
    )
    assert code == 2
    message = caplog.text
    assert "fetch_sources.py" in message


def test_fetcher_tries_every_repository_name(monkeypatch):
    """Renaming the repo on GitHub does not move the LFS blobs."""
    import importlib.util

    script = Path(__file__).resolve().parents[1] / "scripts" / "fetch_sources.py"
    spec = importlib.util.spec_from_file_location("fetch_sources_bases", script)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.delenv("DATAFORGE_SOURCE_BASE", raising=False)
    spec.loader.exec_module(module)

    bases = module.candidate_bases()
    assert len(bases) >= 2
    assert any("/InfraCore/" in base for base in bases)
    assert all(base.startswith("https://") and base.endswith("/source/") for base in bases)


def test_explicit_base_overrides_the_defaults():
    import importlib.util

    script = Path(__file__).resolve().parents[1] / "scripts" / "fetch_sources.py"
    spec = importlib.util.spec_from_file_location("fetch_sources_override", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    assert module.candidate_bases("file:///tmp/x/") == ["file:///tmp/x/"]


def test_environment_base_is_used_when_present(monkeypatch):
    import importlib.util

    script = Path(__file__).resolve().parents[1] / "scripts" / "fetch_sources.py"
    spec = importlib.util.spec_from_file_location("fetch_sources_env", script)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setenv("DATAFORGE_SOURCE_BASE", "https://example.invalid/src/")
    spec.loader.exec_module(module)

    assert module.candidate_bases() == ["https://example.invalid/src/"]
