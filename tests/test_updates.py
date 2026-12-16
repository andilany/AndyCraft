import json
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

import andycraft.filesystem as fs
from andycraft import registry_sources, rules
from andycraft.cli import app
from andycraft.errors import ConfigurationError, SafetyError
from andycraft.installation import _encode, rollback_project
from andycraft.lifecycle import uninstall_project
from andycraft.models import ContextMode
from andycraft.project import ProjectPaths
from andycraft.sync import init_project, sync_project


def run(*args, code=0):
    result = CliRunner().invoke(app, list(args))
    assert result.exit_code == code, (result.output, result.exception)
    return json.loads(result.stdout)


def tree(root):
    return {f.relative_to(root): f.read_bytes() for f in root.rglob("*") if f.is_file()}


@pytest.fixture
def project(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    paths = ProjectPaths(tmp_path)
    paths.codex.write_bytes(b"Local guidance\r\n")
    init_project(tmp_path, "minimal", False, ("codex",), context_mode=ContextMode.COMPACT)
    return paths


def test_updates_preserve_ownership_preview_and_rollback(project):
    old = tree(project.root)
    run("init", "--profile", "minimal", "--ide", "codex", "--json")
    assert old == tree(project.root)
    assert project.codex.read_bytes().startswith(b"Local guidance\r\n")
    assert "Independent Judgment" not in project.codex.read_text()
    run("rules", "enable", "behavior.independent-judgment", "--dry-run", "--json")
    assert old == tree(project.root)
    run("rules", "enable", "behavior.independent-judgment", "--json")
    assert "Independent Judgment" in project.codex.read_text()
    assert not run("update", "--check", "--json")["changed"]
    project.codex.write_bytes(project.codex.read_bytes() + b"My additional notes\r\n")
    before = tree(project.root)
    run("rollback", "--dry-run", "--json")
    assert tree(project.root) == before
    run("rollback", "--json")
    assert project.codex.read_bytes() == old[Path("AGENTS.md")] + b"My additional notes\r\n"
    assert project.lock.read_bytes() == old[project.lock.relative_to(project.root)]
    assert not sync_project(project.root, dry_run=True).changed


def test_lock_conflict_is_non_destructive_and_user_can_review(project):
    project.codex.write_bytes(project.codex.read_bytes().replace(b"Inspect", b"Consult"))
    original = tree(project.root)
    with pytest.raises(ConfigurationError, match="Local"):
        sync_project(project.root, dry_run=False)
    assert original == tree(project.root)
    assert any(item["code"] == "local_changes" for item in run("doctor", "--json", code=1))


def test_corrupt_lock_is_not_silently_adopted(project):
    project.lock.write_text("{}")
    with pytest.raises(ConfigurationError, match="lock"):
        sync_project(project.root, dry_run=False)
    assert project.lock.read_text() == "{}"


def test_failed_update_restores_files(project, monkeypatch):
    project.project_rules.write_text("New project requirements\n")
    original = tree(project.root)
    write = fs._atomic_write

    def fail(path, content):
        if path == project.lock:
            raise OSError("locked")
        write(path, content)

    monkeypatch.setattr(fs, "_atomic_write", fail)
    with pytest.raises(OSError, match="locked"):
        sync_project(project.root, dry_run=False)
    assert tree(project.root) == original


def test_offline_pin_old_version_and_update(project):
    run("rules", "enable", "quality.ruff", "--json")
    run("rules", "pin", "quality.ruff", "1.0.0", "--json")
    assert "must use Ruff" in project.codex.read_text()
    assert not run("update", "--check", "--json")["changed"]
    assert json.loads(project.lock.read_text())["rules"]["quality.ruff"]["version"] == "1.0.0"
    before = tree(project.root)
    run("rules", "pin", "quality.ruff", "9.0.0", "--json", code=1)
    assert tree(project.root) == before
    run("rules", "unpin", "quality.ruff", "--json")
    assert "must use Ruff" not in project.codex.read_text()
    run("rules", "disable", "quality.ruff", "--json")
    assert "quality.ruff" not in project.generated.read_text()


def test_context_unavailable_version_does_not_hide_unrelated_topics(project):
    receipt = json.loads(project.lock.read_text())
    schema = receipt.pop("schema")
    receipt.pop("sha256")
    receipt["rules"]["core.verification"]["version"] = "0.1.0"
    project.lock.write_text(_encode(schema, receipt), encoding="utf-8")
    before = tree(project.root)
    runner = CliRunner()
    assert runner.invoke(app, ["context", "core.verification"]).exit_code == 1
    assert runner.invoke(app, ["context", "core.external-actions"]).exit_code == 0
    listing = runner.invoke(app, ["context"])
    assert listing.exit_code == 0, listing.output
    assert "core.external-actions" in listing.stdout
    assert "core.verification" not in listing.stdout
    assert tree(project.root) == before


def test_preview_budget_and_progress_interval(project):
    project.manifest.write_text(
        "progress_seconds = 125\nmax_context_tokens = 1\n" + project.manifest.read_text()
    )
    run("rules", "enable", "behavior.progress-updates", "--json")
    assert "125 seconds" in project.codex.read_text()
    assert "security.secrets" in project.codex.read_text()
    assert any(item["code"] == "context_over_budget" for item in run("doctor", "--json"))
    project.manifest.write_text(project.manifest.read_text().replace("125", "135"))
    old = tree(project.root)
    assert run("update", "--check", "--json", code=1)["changed"]
    assert "135 seconds" in str(run("diff", "--json"))
    run("update", "--dry-run", "--json")
    assert tree(project.root) == old
    run("update", "--json")
    assert "135 seconds" in project.codex.read_text()
    run("rollback", "--json")
    assert "125 seconds" in project.codex.read_text()


def test_cli_new_empty_project_and_multiple_harnesses(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    args = [
        "init",
        "--json",
        "--ide",
        "codex",
        "--ide",
        "codex",
        "--ide",
        "zed",
        "--ide",
        "claude",
        "--model",
        "gpt-6.3-astra",
        "--mode",
        "strict",
    ]
    assert run(*args)["profiles"] == ["minimal"]
    assert not run(*args)["changed"]
    assert run("detect", "--json")["models"] == ["gpt-6.3-astra"]
    run("init", "--context", "full", "--json", code=1)
    first = run("rules", "explain", "execution.task-completion", "--json")
    assert first["delivery"] == "excluded"
    assert "opt-in" in first["reason"]
    assert first["native_behavior"] == ["codex"]
    assert all(row["id"] for row in run("rules", "explain", "--json"))
    assert not run("sync", "--check", "--json")["changed"]


def test_legacy_orphan_generated_and_foreign_rollback_are_preserved(project):
    project.undo.write_text("Personal notes")
    with pytest.raises(ConfigurationError, match="rollback"):
        uninstall_project(project.root, dry_run=False, purge=False)
    assert project.undo.read_text() == "Personal notes"
    project.lock.unlink()
    project.generated.write_text("Manual text")
    with pytest.raises(ConfigurationError, match="unrecognized"):
        sync_project(project.root, dry_run=False)
    with pytest.raises(ConfigurationError, match="unrecognized"):
        uninstall_project(project.root, dry_run=False, purge=False)
    assert project.generated.read_text() == "Manual text"


@pytest.mark.parametrize(
    "key", ["../elsewhere", ".andycraft/project.md", ".git/config", "C:/notes"]
)
def test_forged_rollback_cannot_expand_write_scope(project, key):
    item = {"previous": "attack", "expected": None}
    project.undo.write_text(_encode("andycraft.rollback.v1", {"files": {key: item}}))
    before = tree(project.root)
    with pytest.raises(SafetyError):
        rollback_project(project.root, dry_run=False)
    assert tree(project.root) == before


def test_bad_manifest_in_rollback_is_rejected(project):
    run("rules", "enable", "quality.ruff", "--json")
    files = json.loads(project.undo.read_text())["files"]
    files[".andycraft.toml"]["previous"] = 'profile="'
    project.undo.write_text(_encode("andycraft.rollback.v1", {"files": files}))
    before = tree(project.root)
    with pytest.raises(ConfigurationError, match="TOML"):
        rollback_project(project.root, dry_run=False)
    assert tree(project.root) == before


def test_detect_manual_duplicates_and_potential_contradiction(project):
    project.project_rules.write_text(
        "Read-only Git inspection is allowed unless the user forbids it.\n"
        "Never report skipped or unavailable verification explicitly.\n"
    )
    run("sync", "--json")
    issues = run("doctor", "--json")
    assert {"possible_conflict", "duplicate_rule"} <= {i["code"] for i in issues}


def test_torch_does_not_install_cuda_by_itself(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "requirements.txt").write_text("torch\nfastapi\n")
    run("init", "--ide", "codex", "--json")
    profile = run("detect", "--json")
    assert profile["primary"] == "fastapi-backend"
    assert "ml.gpu-cuda" not in json.loads(ProjectPaths(tmp_path).lock.read_text())["rules"]


def test_invalid_init_cannot_leave_unreadable_manifest(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for flag in ("--model", "--scope"):
        run("init", "--profile", "minimal", flag, "", "--json", code=1)
        assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("pinned", [False, True])
def test_real_catalog_upgrade_keeps_installed_version_until_apply(tmp_path, monkeypatch, pinned):
    root = tmp_path / "project"
    root.mkdir()
    monkeypatch.chdir(root)
    paths = ProjectPaths(root)
    original = rules.resource_path
    old = tmp_path / "previous-package"
    shutil.copytree(Path(__file__).parents[1] / "rules", old)
    old_rule = old / "history/quality.ruff@1.0.0.md"
    old_rule.replace(old / "quality/ruff.md")
    with monkeypatch.context() as packaged:

        def previous(kind):
            return old if kind == "rules" else original(kind)

        packaged.setattr(rules, "resource_path", previous)
        packaged.setattr(registry_sources, "resource_path", previous)
        (old / "catalog.sha256").write_text(registry_sources.catalog_digest() + "\n")
        run("init", "--profile", "python-backend", "--ide", "codex", "--json")
        if pinned:
            run("rules", "pin", "quality.ruff", "--json")

    before = tree(root)
    preview = run("update", "--check", "--json", code=0 if pinned else 1)
    assert preview["changed"] == (not pinned)
    assert tree(root) == before
    assert "quality.ruff  Ruff" in CliRunner().invoke(app, ["context"]).stdout
    assert "must use Ruff" in CliRunner().invoke(app, ["context", "quality.ruff"]).stdout
    if pinned:
        assert not run("update", "--json")["changed"]
    else:
        assert "1.0.0 -> 1.1.0" in run("diff", "--json")["diff"]
        run("update", "--json")
        assert json.loads(paths.lock.read_text())["rules"]["quality.ruff"]["version"] == "1.1.0"
        assert (
            "If the project uses Ruff"
            in CliRunner().invoke(app, ["context", "quality.ruff"]).stdout
        )
        run("rollback", "--json")
        assert tree(root) == before
        assert "must use Ruff" in CliRunner().invoke(app, ["context", "quality.ruff"]).stdout
