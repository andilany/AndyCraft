from pathlib import Path

import pytest

import andycraft.sync as sync
from andycraft.errors import SafetyError
from andycraft.filesystem import WriteScope, apply_plan, plan_delete, plan_write
from andycraft.lifecycle import plan_project_cleanup
from andycraft.models import ContextMode
from andycraft.project import ProjectPaths


@pytest.mark.parametrize("operation", ["create", "replace", "delete", "unchanged"])
def test_stale_plan_fails_before_first_write(tmp_path: Path, operation: str) -> None:
    first = tmp_path / "AGENTS.md"
    last = tmp_path / "CLAUDE.md"
    scope = WriteScope(tmp_path, frozenset((first, last)))
    if operation != "create":
        last.write_bytes(b"old\r\n")
    writes = [plan_write(first, "fresh\n")]
    deletes = []
    if operation == "delete":
        deletes.append(plan_delete(last))
    else:
        writes.append(plan_write(last, "old\n" if operation == "unchanged" else "new\n"))
    last.write_bytes(b"user addition\r\n")

    with pytest.raises(SafetyError, match="Concurrent modification"):
        apply_plan(writes, deletes, dry_run=False, scope=scope)

    assert not first.exists()
    assert last.read_bytes() == b"user addition\r\n"


def test_user_edit_during_adapter_rendering_survives_sync(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = ProjectPaths(tmp_path)
    paths.codex.write_bytes(b"Personal guidance\r\n")
    sync.init_project(tmp_path, "minimal", False, ("codex",), context_mode=ContextMode.COMPACT)
    before = paths.codex.read_bytes()
    original_lock = paths.lock.read_bytes()
    paths.project_rules.write_bytes(b"Changed project guidance\r\n")
    render = sync.render_adapters

    def render_while_editing(*args, **kwargs):
        outputs = render(*args, **kwargs)
        paths.codex.write_bytes(before + b"More guidance\r\n")
        return outputs

    monkeypatch.setattr(sync, "render_adapters", render_while_editing)
    with pytest.raises(SafetyError, match="Concurrent modification"):
        sync.sync_project(tmp_path, dry_run=False)
    assert paths.codex.read_bytes() == before + b"More guidance\r\n"
    assert paths.lock.read_bytes() == original_lock
    assert not paths.undo.exists()


@pytest.mark.parametrize("prefix", [b"", b"Personal guidance\r\n"])
def test_cleanup_rejects_late_user_edit(tmp_path: Path, prefix: bytes) -> None:
    paths = ProjectPaths(tmp_path)
    paths.codex.write_bytes(prefix)
    sync.init_project(tmp_path, "minimal", False, ("codex",))
    writes, deletes, _ = plan_project_cleanup(paths, purge=False)
    edited = paths.codex.read_bytes() + b"Do not remove this\n"
    paths.codex.write_bytes(edited)
    with pytest.raises(SafetyError, match="Concurrent modification"):
        apply_plan(writes, deletes, dry_run=False, scope=sync._scope(paths))
    assert paths.codex.read_bytes() == edited
    assert paths.generated.is_file() and paths.manifest.is_file()


@pytest.mark.parametrize("edited", ["project", "manifest"])
def test_changed_selection_input_stops_sync_before_outputs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, edited: str
) -> None:
    paths = ProjectPaths(tmp_path)
    sync.init_project(tmp_path, "minimal", False, ("codex",))
    paths.project_rules.write_bytes(b"Current guidance\r\n")
    target = paths.project_rules if edited == "project" else paths.manifest
    change = target.read_bytes() + b"# New user guidance\r\n"
    original = {p: p.read_bytes() for p in (paths.codex, paths.lock, paths.generated)}
    original_read = sync.render_adapters if edited == "project" else sync.load_manifest

    def edit_after_read(*args, **kwargs):
        result = original_read(*args, **kwargs)
        target.write_bytes(change)
        return result

    monkeypatch.setattr(
        sync, "render_adapters" if edited == "project" else "load_manifest", edit_after_read
    )
    with pytest.raises(SafetyError, match="Concurrent modification"):
        sync.sync_project(tmp_path, dry_run=False)
    assert target.read_bytes() == change
    assert all(p.read_bytes() == content for p, content in original.items())
    assert not paths.undo.exists()
    assert not (tmp_path / ".andycraft-transaction.json").exists()
