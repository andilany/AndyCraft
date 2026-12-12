import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from andycraft import terminal
from andycraft.cli import app
from andycraft.manifest import load_manifest

runner = CliRunner()


def invoke(*args: str, keys: str = "", code: int = 0) -> str:
    result = runner.invoke(app, args, input=keys)
    assert result.exit_code == code, (result.output, result.exception)
    return result.output


@pytest.fixture
def legacy(tmp_path: Path, monkeypatch) -> Path:
    (tmp_path / ".ai-rules.toml").write_text(
        '# Notes\nprofile = "custom"\nides = ["codex"]\n', encoding="utf-8"
    )
    folder = tmp_path / ".ai-rules"
    folder.mkdir()
    (folder / "project.md").write_bytes(b"Keep this text.\r\n")
    child = tmp_path / "module"
    child.mkdir()
    monkeypatch.chdir(child)
    return tmp_path


def snapshot(root: Path) -> dict[Path, bytes]:
    return {f: f.read_bytes() for f in root.rglob("*") if f.is_file()}


def test_migration_prompts_once_and_returns_to_project(legacy):
    before = snapshot(legacy)
    output = invoke("menu", keys="2\n1\nq\n")
    assert output.count("Upgrade this project to AndyCraft?") == 1
    assert ".ai-rules.toml" in output and "migrate" in output
    assert snapshot(legacy) == before
    preview = invoke("menu", keys="1\nn\nq\n")
    assert ".andycraft.toml" in preview and "Cancelled" in preview
    assert snapshot(legacy) == before
    approved = invoke("menu", keys="1\ny\nq\n")
    assert "Migration complete" in approved and "Configured" in approved
    assert not (legacy / ".ai-rules.toml").exists()
    assert (legacy / ".andycraft/project.md").read_bytes() == b"Keep this text.\r\n"
    invoke("sync", "--check")
    invoke("doctor", "--strict")


def test_no_automatic_migration_or_prompt_in_ci(legacy, monkeypatch):
    before = snapshot(legacy)
    assert "andycraft migrate" in invoke()
    assert "andycraft migrate" in invoke("sync", "--dry-run")
    assert "andycraft migrate" not in invoke("sync", "--check", code=1)
    assert isinstance(json.loads(invoke("doctor", "--json", code=1)), list)
    assert json.loads(invoke("explain", "--json"))["mode"] == "full"
    assert "andycraft migrate" in invoke("doctor", code=1)
    monkeypatch.chdir(legacy)
    assert "andycraft migrate" in invoke("init", "--no-interactive", code=1)
    assert snapshot(legacy) == before
    invoke("sync")
    assert (legacy / ".ai-rules.toml").exists()
    assert not (legacy / ".andycraft.toml").exists()


def test_explicit_migrate_modes_and_errors(legacy):
    before = snapshot(legacy)
    assert "Dry run" in invoke("migrate", "--dry-run", "--yes")
    assert "Cancelled" in invoke("migrate", keys="\n")
    assert snapshot(legacy) == before
    invoke("migrate", "--yes")
    invoke("migrate", "--yes", code=1)
    invoke("sync", "--check")


def test_confirmation_cannot_approve_a_different_plan(legacy, monkeypatch):
    instructions = legacy / ".ai-rules/project.md"
    before = snapshot(legacy)

    def edit_while_reviewing(message: str) -> bool:
        instructions.write_bytes(b"Concurrent edit\n")
        return True

    monkeypatch.setattr(terminal, "confirm_change", edit_while_reviewing)
    assert "Preview again" in invoke("migrate", code=1)
    assert snapshot(legacy) == {**before, instructions: b"Concurrent edit\n"}


def test_menu_decline_then_return_to_migration(legacy):
    confirm = "да"
    output = invoke("--lang", "ru", "menu", keys=f"2\nmigrate\n{confirm}\nq\n")
    assert output.count("Обновить проект до AndyCraft?") == 1
    assert "Переход на AndyCraft завершён" in output
    assert (legacy / ".andycraft.toml").is_file()
    invoke("sync", "--check")


def test_global_menu_requires_review_and_scopes_agent(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    agent_home = tmp_path / "codex"
    monkeypatch.setenv("CODEX_HOME", str(agent_home))
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    invoke("menu", keys="bootstrap\n1\nn\nq\n")
    assert not list(tmp_path.iterdir())
    invoke("menu", keys="bootstrap\n1\ny\nq\n")
    assert list(snapshot(tmp_path)) == [agent_home / "AGENTS.md"]


def test_pins_budget_and_source_marker(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    invoke("init", "--profile", "custom", "--ide", "codex")
    note = tmp_path / "decision.md"
    note.write_text("Agreed.\n", encoding="utf-8")
    before = snapshot(tmp_path)
    assert "decision.md" in invoke("menu", keys="source\ndecision.md\nq\n")
    assert snapshot(tmp_path) == before
    manifest = tmp_path / ".andycraft.toml"
    invoke("menu", keys="settings\npins\n1\ny\nbudget\n-1\n50000\ny\nq\nq\n")
    selected = load_manifest(manifest)
    assert selected.max_context_bytes == 50000
    assert len(selected.always_modules) == 1
    assert selected.always_modules[0] in invoke("context")
    invoke("menu", keys="settings\nbudget\n0\ny\npins\nnone\ny\nq\nq\n")
    assert load_manifest(manifest).always_modules == []
    assert load_manifest(manifest).max_context_bytes is None
    invoke("sync", "--check")


def test_settings_stop_if_manifest_changes_while_confirming(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    invoke("init", "--profile", "custom", "--ide", "codex")
    manifest = tmp_path / ".andycraft.toml"
    original = snapshot(tmp_path)
    changed = manifest.read_bytes().replace(b'"codex"', b'"claude"')

    def concurrent_edit(message: str) -> bool:
        manifest.write_bytes(changed)
        return True

    monkeypatch.setattr(terminal, "confirm_change", concurrent_edit)
    output = invoke("menu", keys="settings\nbudget\n5000\nq\n")
    assert "Manifest changed" in output
    assert snapshot(tmp_path) == {**original, manifest: changed}


def test_menu_language_and_readonly_topics(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    setting = tmp_path / "personal" / "language"
    monkeypatch.setattr(terminal, "language_path", lambda: setting)
    output = invoke("--lang", "ru", "menu", keys="language\n2\nq\n")
    assert "Настроить проект" in output and "Set up this project" in output
    assert setting.read_text().strip() == "en"
    invoke("init", "--profile", "fastapi-backend", "--ide", "codex")
    before = snapshot(tmp_path)
    result = invoke("menu", keys="context\nbackend.fastapi\nfacts\nq\n")
    assert "# FastAPI" in result and "Local observations" in result
    assert snapshot(tmp_path) == before


def test_menu_settings_are_reviewed_and_preserve_unrelated_values(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    invoke("init", "--profile", "custom", "--ide", "codex")
    settings = tmp_path / ".andycraft.toml"
    settings.write_text('# Note\nother = "keep"\n' + settings.read_text(), encoding="utf-8")
    before = snapshot(tmp_path)
    invoke("menu", keys="settings\nmode\nfull\nn\nq\nq\n")
    assert snapshot(tmp_path) == before
    invoke("menu", keys="settings\nmode\nfull\ny\nbudget\n4096\ny\nagents\n2\ny\nq\nq\n")
    selected = load_manifest(settings)
    assert selected.context_mode == "full" and selected.max_context_bytes == 4096
    assert selected.ides == ["claude"]
    assert "# Note" in settings.read_text() and 'other = "keep"' in settings.read_text()
    assert not (tmp_path / "AGENTS.md").exists()
    assert (tmp_path / "CLAUDE.md").exists()
    invoke("sync", "--check")
