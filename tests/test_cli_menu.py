from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from andycraft.cli import app
from andycraft.manifest import load_manifest

runner = CliRunner()


def test_no_args_outside_terminal_prints_help_without_writing(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app)
    assert result.exit_code == 0
    assert "menu" in result.stdout
    assert "doctor" in result.stdout
    assert not list(tmp_path.iterdir())


def test_menu_retries_invalid_choice_and_cancels_setup(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["menu"], input="abc\n1\nnone\n1\nn\nq\n")
    assert result.exit_code == 0, result.output
    assert "Invalid" in result.output
    assert "CREATE" in result.stdout
    assert "Cancelled" in result.stdout
    assert not list(tmp_path.iterdir())


def test_menu_refreshes_after_setup_and_sync_can_be_declined(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    setup = runner.invoke(app, ["menu"], input="1\nnone\n1,6\ny\nq\n")
    assert setup.exit_code == 0, setup.output
    assert "Sync" in setup.stdout
    assert load_manifest(tmp_path / ".andycraft.toml").ides == ["codex", "opencode"]
    generated = tmp_path / ".andycraft" / "generated.md"
    generated.write_text("stale", encoding="utf-8")
    result = runner.invoke(app, ["menu"], input="2\nn\nq\n")
    assert result.exit_code == 0, result.output
    assert "MODIFY" in result.stdout
    assert generated.read_text(encoding="utf-8") == "stale"
    applied = runner.invoke(app, ["menu"], input="2\ny\nq\n")
    assert applied.exit_code == 0, applied.output
    assert "AndyCraft" in generated.read_text(encoding="utf-8")


def test_interactive_ai_choices_do_not_force_python(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / "package.json").write_text('{"dependencies":{"openai":"*"}}', encoding="utf-8")
    result = runner.invoke(app, ["init", "--interactive"], input="\n\n6\ny\n")
    assert result.exit_code == 0, result.output
    manifest = load_manifest(tmp_path / ".andycraft.toml")
    assert manifest.ides == ["opencode"]
    assert not manifest.language
    assert {"ml.llm-integrations", "ml.evaluations"} <= set(manifest.include_modules)
    assert "ml.agent-tools" not in manifest.include_modules


def test_wizard_honors_explicit_base_profile_and_agent_default(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    args = ["init", "--interactive", "--profile", "ai-app", "--ide", "devin"]
    result = runner.invoke(app, args, input="none\n\ny\n")
    assert result.exit_code == 0, result.output
    manifest = load_manifest(tmp_path / ".andycraft.toml")
    assert manifest.ides == ["devin"]
    assert manifest.profile == "ai-app"
    assert "ml.evaluations" in runner.invoke(app, ["explain"]).stdout


@pytest.mark.parametrize("flag", ["--ide", "--profile"])
def test_invalid_wizard_defaults_fail_before_prompting(tmp_path: Path, monkeypatch, flag) -> None:
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["init", "--interactive", flag, "not-valid"])
    assert result.exit_code == 1
    assert "Unknown" in result.stderr
    assert "Interactive AndyCraft setup" not in result.stdout
    assert not list(tmp_path.iterdir())


def test_catalog_search_readonly_and_machine_readable(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["catalog", "OPENCODE", "--json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == [
        {"kind": "agent", "id": "opencode", "description": "OpenCode"}
    ]
    assert "fastapi-backend" in runner.invoke(app, ["catalog", "fastapi"]).stdout
    assert "ml.llm-integrations" in runner.invoke(app, ["catalog", "llm"]).stdout
    assert not list(tmp_path.iterdir())


def test_menu_catalog_review_cancel_and_apply(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert runner.invoke(app, ["init", "--profile", "custom", "--ide", "devin"]).exit_code == 0
    manifest = tmp_path / ".andycraft.toml"
    before = manifest.read_bytes()
    declined = runner.invoke(app, ["menu"], input="3\nai-app\n1\nn\nq\n")
    assert declined.exit_code == 0, declined.output
    assert "MODIFY" in declined.stdout
    assert manifest.read_bytes() == before
    added = runner.invoke(app, ["menu"], input="3\nai-app\n1\ny\nq\n")
    assert added.exit_code == 0, added.output
    assert load_manifest(manifest).extra_profiles == ["ai-app"]
    assert "custom, ai-app" in added.stdout


def test_doctor_and_menu_handle_invalid_managed_block(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert runner.invoke(app, ["init", "--profile", "custom", "--ide", "devin"]).exit_code == 0
    path = tmp_path / "AGENTS.md"
    text = "<!-- andycraft:start -->\n"
    path.write_text(text, encoding="utf-8")
    result = runner.invoke(app, ["doctor", "--json"])
    assert result.exit_code == 1
    assert json.loads(result.stdout)[0]["level"] == "ERROR"
    session = runner.invoke(app, ["menu"], input="1\n2\nq\n")
    assert session.exit_code == 0, session.output
    assert "Invalid AndyCraft managed block" in session.output
    assert path.read_text(encoding="utf-8") == text


def test_doctor_json_and_strict_are_readonly(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    missing = runner.invoke(app, ["doctor", "--json"])
    assert missing.exit_code == 1
    assert json.loads(missing.stdout)[0]["code"] == "manifest_missing"
    assert runner.invoke(app, ["init", "--profile", "custom", "--ide", "codex"]).exit_code == 0
    default = runner.invoke(app, ["doctor", "--json"])
    assert default.exit_code == 0
    assert json.loads(default.stdout)[0]["code"] == "project_rules_incomplete"
    strict = runner.invoke(app, ["doctor", "--json", "--strict"])
    assert strict.exit_code == 1
    assert strict.stdout == default.stdout
    project = tmp_path / ".andycraft" / "project.md"
    project.write_text("# Project\n", encoding="utf-8")
    stale = runner.invoke(app, ["doctor", "--json", "--strict"])
    assert stale.exit_code == 1
    assert [item["code"] for item in json.loads(stale.stdout)] == ["codex_adapter_outdated"]
    assert runner.invoke(app, ["sync"]).exit_code == 0
    assert "# Project\n" in (tmp_path / "AGENTS.md").read_text(encoding="utf-8")
    assert runner.invoke(app, ["doctor", "--strict"]).exit_code == 0


def test_sync_check_reports_pending_changes_without_writing(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert runner.invoke(app, ["init", "--profile", "custom", "--ide", "codex"]).exit_code == 0
    assert runner.invoke(app, ["sync", "--check"]).exit_code == 0
    path = tmp_path / "AGENTS.md"
    path.write_text("local notes\n", encoding="utf-8")
    check = runner.invoke(app, ["sync", "--check"])
    assert check.exit_code == 1
    assert "AGENTS.md" in check.stdout
    assert path.read_text(encoding="utf-8") == "local notes\n"
    assert runner.invoke(app, ["sync"]).exit_code == 0
    assert runner.invoke(app, ["sync", "--check"]).exit_code == 0


@pytest.mark.parametrize("text", ["", " \n"])
def test_empty_project_is_incomplete_but_synced(tmp_path: Path, monkeypatch, text) -> None:
    monkeypatch.chdir(tmp_path)
    args = ["init", "--profile", "custom", "--ide", "cursor", "--ide", "copilot"]
    assert runner.invoke(app, args).exit_code == 0
    project = tmp_path / ".andycraft" / "project.md"
    project.write_text(text, encoding="utf-8")
    assert runner.invoke(app, ["sync"]).exit_code == 0
    assert runner.invoke(app, ["sync", "--check"]).exit_code == 0
    result = runner.invoke(app, ["doctor", "--json", "--strict"])
    assert result.exit_code == 1
    assert [item["code"] for item in json.loads(result.stdout)] == ["project_rules_incomplete"]
    assert project.read_text(encoding="utf-8") == text


@pytest.mark.parametrize("args", [["--no-interactive"], ["--profile", "custom"]])
def test_init_does_not_replace_existing_manifest(tmp_path: Path, monkeypatch, args) -> None:
    monkeypatch.chdir(tmp_path)
    manifest = tmp_path / ".andycraft.toml"
    manifest.write_text('profile = "fastapi-backend"\n', encoding="utf-8")
    result = runner.invoke(app, ["init", *args])
    assert result.exit_code == 1
    assert "reconfigure" in result.stderr
    assert manifest.read_text(encoding="utf-8") == 'profile = "fastapi-backend"\n'
    assert list(tmp_path.iterdir()) == [manifest]


@pytest.mark.parametrize("source", [".andycraft/project.md", ".andycraft.toml"])
def test_linked_inputs_are_not_copied_into_adapters(tmp_path: Path, monkeypatch, source) -> None:
    root = tmp_path / "project"
    root.mkdir()
    monkeypatch.chdir(root)
    assert runner.invoke(app, ["init", "--profile", "custom", "--ide", "copilot"]).exit_code == 0
    target = root / source
    original = tmp_path / "outside.txt"
    original.write_text('profile = "ai-app"\n', encoding="utf-8")
    target.unlink()
    target.symlink_to(original)
    adapter = root / ".github" / "copilot-instructions.md"
    before = adapter.read_bytes()
    result = runner.invoke(app, ["sync"])
    assert result.exit_code == 1
    assert adapter.read_bytes() == before
    doctor = runner.invoke(app, ["doctor", "--json"])
    assert doctor.exit_code == 1
    assert json.loads(doctor.stdout)[0]["level"] == "ERROR"
