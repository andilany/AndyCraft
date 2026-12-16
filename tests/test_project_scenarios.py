"""Offline project shapes. These exercise the CLI, not model compliance."""

import json
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from andycraft.cli import app


@pytest.mark.parametrize(
    ("project", "profile", "files"),
    [
        ("fastapi", "fastapi-backend", {}),
        ("vite", "frontend", {"package.json": '{"dependencies":{"react":"19","vite":"7"}}'}),
        ("ml", "ml-ai", {"pipeline.py": "def tokenize(text): return text.split()\n"}),
        ("mcp", "ai-app", {"pyproject.toml": '[project]\nname="tools"\ndependencies=["mcp"]'}),
        ("mono", "fullstack", {"web/AGENTS.md": "Only web", "api/AGENTS.md": "Only API"}),
        (
            "desktop",
            "minimal",
            {"pyproject.toml": '[project]\nname="app"\ndependencies=["PySide6"]'},
        ),
    ],
)
def test_project_round_trip(tmp_path, monkeypatch, project, profile, files):
    root = tmp_path / project
    fixture = Path(__file__).parent / "fixtures" / "projects" / project
    if fixture.is_dir():
        shutil.copytree(fixture, root)
    else:
        root.mkdir()
    monkeypatch.chdir(root)
    for path, content in {"AGENTS.md": "Team\r\n確認", **files}.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes(content.encode())

    def snapshot():
        return {f.relative_to(root): f.read_bytes() for f in root.rglob("*") if f.is_file()}

    def run(*args, readonly=False):
        before = snapshot()
        result = CliRunner().invoke(app, list(args))
        assert result.exit_code == 0, (args, result.output, result.exception)
        if readonly:
            assert snapshot() == before
        return result.stdout

    original = snapshot()
    options = ["--profile", profile, "--ide", "codex", "--no-interactive"]
    run("init", *options, "--dry-run", readonly=True)
    run("init", *options)
    project_file = Path(".andycraft/project.md")
    contract = b"Preserve the public interface.\r\n"
    project_file.write_bytes(contract)
    assert isinstance(json.loads(run("facts", "--json", readonly=True)), list)
    run("sync")
    run("sync", "--check", readonly=True)
    run("sync", readonly=True)
    run("context", readonly=True)
    report = json.loads(run("explain", "--json", readonly=True))
    assert report["mode"] == "compact"
    assert report["agents"]["codex"]["total_bytes"] == (root / "AGENTS.md").stat().st_size
    run("doctor", "--strict", "--json", readonly=True)
    run("update", "--check", readonly=True)
    run("reconfigure", *options, "--context", "full", "--dry-run", readonly=True)
    run("reconfigure", *options, "--context", "full", "--yes")
    assert json.loads(run("explain", "--json", readonly=True))["mode"] == "full"
    run("rollback")
    run("sync", "--check", readonly=True)
    run("uninstall", "--dry-run", readonly=True)
    run("uninstall", "--yes")
    assert snapshot() == {**original, project_file: contract}
