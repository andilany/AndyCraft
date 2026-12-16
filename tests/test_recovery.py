"""Crash probes deliberately bypass Python exception handlers and finally blocks."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

import andycraft.filesystem as fs
from andycraft.cli import app
from andycraft.installation import _encode
from andycraft.models import ContextMode
from andycraft.project import ProjectPaths
from andycraft.sync import init_project, sync_project

JOURNAL = ".andycraft-transaction.json"
CHILD = """
import os
import sys
from pathlib import Path
import andycraft.filesystem as fs
from andycraft.cli import app

replace = fs._replace
def interrupt(item, expected, scope):
    replace(item, expected, scope)
    if item.path.name == sys.argv[1]:
        os._exit(79)
fs._replace = interrupt
app(args=sys.argv[2:])
"""


def crash(root, filename, *args):
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1] / "src"))
    result = subprocess.run(  # noqa: S603 - fixed probe code and test-owned CLI arguments
        [sys.executable, "-c", CHILD, filename, *args],
        cwd=root,
        env=env,
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 79, result.stderr.decode(errors="replace")
    assert (root / JOURNAL).is_file()


def command(*args, code=0):
    result = CliRunner().invoke(app, [*args, "--json"])
    assert result.exit_code == code, (result.exception, result.stdout)
    return json.loads(result.stdout)


def tree(root):
    return {f.relative_to(root): f.read_bytes() for f in root.rglob("*") if f.is_file()}


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    paths = ProjectPaths(tmp_path)
    paths.codex.write_bytes(b"Manual preamble\r\n")
    init_project(tmp_path, "minimal", False, ("codex", "claude"), context_mode=ContextMode.COMPACT)
    paths.codex.write_bytes(paths.codex.read_bytes() + b"Manual suffix\r\n")
    paths.project_rules.write_bytes(b"Keep the public API stable.\n")
    return paths


def test_killed_writer_recover_twice_preserves_unmanaged_text_and_previous_undo(project):
    sync_project(project.root, dry_run=False)
    assert project.undo.exists()
    before = tree(project.root)
    crash(project.root, "rules.lock.json", "rules", "enable", "quality.ruff")
    journal = project.root / JOURNAL
    assert b"Manual preamble" not in journal.read_bytes()
    assert b"Manual suffix" not in journal.read_bytes()
    crashed = tree(project.root)
    assert command("doctor", code=1)[0]["code"] == "interrupted_transaction"
    assert "recover" in command("update", code=1)["error"]
    assert "recover" in command("update", "--check", code=1)["error"]
    plan = command("recover", "--dry-run")
    assert "AGENTS.md" in plan["writes"]
    assert JOURNAL in plan["deletes"]
    assert "Manual" not in json.dumps(plan)
    assert tree(project.root) == crashed
    crash(project.root, "AGENTS.md", "recover")
    assert command("recover")["changed"]
    assert tree(project.root) == before
    assert not command("recover")["changed"]
    assert not command("update", "--check")["changed"]


@pytest.mark.parametrize("old", [None, b"", b"Local guidance", b"Keep CRLF\r\n"])
def test_crash_in_first_init_after_entries(tmp_path, monkeypatch, old):
    monkeypatch.chdir(tmp_path)
    if old is not None:
        (tmp_path / "AGENTS.md").write_bytes(old)
    original = tree(tmp_path)
    crash(tmp_path, "rules.lock.json", "init", "--profile", "minimal", "--ide", "codex")
    monkeypatch.chdir(tmp_path / ".andycraft")
    assert command("recover")["changed"]
    assert tree(tmp_path) == original


def test_crash_during_uninstall_before_manifestless_recovery(project):
    before = tree(project.root)
    crash(project.root, "project.md", "uninstall", "--purge", "--yes")
    assert not project.manifest.exists()
    assert command("recover")["changed"]
    assert tree(project.root) == before


@pytest.mark.parametrize("old", [b"", b"Local guidance", b" \t\r\n"])
def test_crash_while_restoring_original_entry(tmp_path, monkeypatch, old):
    monkeypatch.chdir(tmp_path)
    entry = tmp_path / "AGENTS.md"
    entry.write_bytes(old)
    init_project(tmp_path, "minimal", False, ("codex",))
    before = tree(tmp_path)
    crash(tmp_path, "AGENTS.md", "uninstall", "--yes")
    assert entry.read_bytes() == old
    assert b"Local guidance" not in (tmp_path / JOURNAL).read_bytes()
    assert command("recover")["changed"]
    assert tree(tmp_path) == before


@pytest.mark.parametrize("filename", ["rules.lock.json", ".ai-rules.toml"])
def test_crash_during_migration_before_or_after_legacy_cleanup(tmp_path, monkeypatch, filename):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".ai-rules.toml").write_text('profile = "minimal"\nides = ["codex"]\n')
    (tmp_path / ".ai-rules").mkdir()
    (tmp_path / ".ai-rules/project.md").write_bytes(b"Team instructions\r\n")
    before = tree(tmp_path)
    crash(tmp_path, filename, "migrate", "--yes")
    assert (tmp_path / ".andycraft.toml").exists()
    assert (tmp_path / ".ai-rules.toml").exists() == (filename == "rules.lock.json")
    assert (tmp_path / ".ai-rules/project.md").exists() == (filename == "rules.lock.json")
    assert command("doctor", code=1)[0]["code"] == "interrupted_transaction"
    assert command("recover")["changed"]
    assert tree(tmp_path) == before


def test_interrupt_rollback_keeps_completed_update_and_undo(project):
    command("rules", "enable", "quality.ruff")
    before = tree(project.root)
    crash(project.root, "rollback.json", "rollback")
    assert not project.undo.exists()
    command("recover")
    assert tree(project.root) == before
    assert command("rollback")["changed"]


def test_interrupted_before_first_write_has_only_journal(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    crash(tmp_path, JOURNAL, "init", "--profile", "minimal", "--ide", "codex")
    assert list(tree(tmp_path)) == [Path(JOURNAL)]
    plan = command("recover", "--dry-run")
    assert not plan["writes"] and plan["deletes"] == [JOURNAL]
    assert command("recover") == plan
    assert not tree(tmp_path)


def test_external_change_during_interruption_blocks_all_recovery(project):
    crash(project.root, "rules.lock.json", "update")
    project.codex.write_bytes(project.codex.read_bytes() + b"My additional edits")
    after = tree(project.root)
    for args in (["--dry-run"], []):
        assert "AGENTS.md" in command("recover", *args, code=1)["error"]
        assert tree(project.root) == after


@pytest.mark.parametrize(
    "bad_path",
    [
        "../outside.md",
        ".andycraft/other.md",
        JOURNAL,
        ".cursor/rules/notes.mdc",
        ".github/workflows/release.yml",
        ".git/config",
    ],
)
def test_forged_journal_cannot_expand_targets(project, bad_path):
    crash(project.root, "rules.lock.json", "update")
    path = project.root / JOURNAL
    data = json.loads(path.read_text(encoding="utf-8"))
    data["files"][bad_path] = next(iter(data["files"].values()))
    path.write_text(_encode(data["schema"], {"files": data["files"]}), encoding="utf-8")
    before = tree(project.root)
    command("recover", code=1)
    assert tree(project.root) == before


def test_corrupt_journal_and_symlink_are_never_overwritten(project, tmp_path_factory):
    journal = project.root / JOURNAL
    journal.write_bytes(b"not valid JSON")
    before = tree(project.root)
    command("recover", code=1)
    command("update", code=1)
    assert tree(project.root) == before
    journal.unlink()
    outside = tmp_path_factory.mktemp("outside") / "journal"
    outside.write_bytes(b"unrelated content")
    journal.symlink_to(outside)
    command("recover", code=1)
    command("update", code=1)
    assert journal.is_symlink() and outside.read_bytes() == b"unrelated content"


def test_second_process_does_not_enter_active_writer(project):
    from andycraft.transactions import writer_lock

    initial = tree(project.root)
    child = "from andycraft.cli import app;app()"
    env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1] / "src"))
    with writer_lock(project.root):
        for command_name in ("update", "recover"):
            result = subprocess.run(  # noqa: S603 - fixed CLI commands under this interpreter
                [sys.executable, "-c", child, command_name, "--json"],
                cwd=project.root,
                env=env,
                capture_output=True,
                timeout=30,
                check=False,
            )
            assert result.returncode == 1
            assert "another" in json.loads(result.stdout)["error"].lower()
    assert tree(project.root) == initial
    assert command("update")["changed"]


def test_failure_after_file_replacement_keeps_recovery_data(project, monkeypatch):
    original = tree(project.root)
    replace = fs._replace

    def fail_after_replace(item, expected, scope):
        replace(item, expected, scope)
        if item.path == project.codex:
            raise OSError("interrupted after replacement")

    with monkeypatch.context() as patch:
        patch.setattr(fs, "_replace", fail_after_replace)
        with pytest.raises(OSError, match="interrupted"):
            sync_project(project.root, dry_run=False)
    assert command("recover")["changed"]
    assert tree(project.root) == original
