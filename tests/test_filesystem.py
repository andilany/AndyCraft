import sys
from pathlib import Path

import pytest

from andycraft.errors import SafetyError
from andycraft.filesystem import (
    WriteScope,
    apply_deletes,
    apply_plan,
    apply_writes,
    plan_delete,
    plan_write,
)


def test_dry_run_reports_change_without_writing(tmp_path: Path) -> None:
    path = tmp_path / ".andycraft" / "generated.md"
    write = plan_write(path, "content\n")
    scope = WriteScope(root=tmp_path, allowed_prefixes=(tmp_path / ".andycraft",))

    applied = apply_writes((write,), dry_run=True, scope=scope)

    assert applied[0].changed is True
    assert not path.exists()


def test_real_write_is_atomic_and_unchanged_content_is_noop(tmp_path: Path) -> None:
    path = tmp_path / "AGENTS.md"
    scope = WriteScope(root=tmp_path, allowed_exact=frozenset({path}))
    first = apply_writes((plan_write(path, "hello\n"),), dry_run=False, scope=scope)
    second = apply_writes((plan_write(path, "hello\n"),), dry_run=False, scope=scope)

    assert first[0].changed is True
    assert second[0].changed is False
    assert path.read_text(encoding="utf-8") == "hello\n"
    assert not list(tmp_path.glob(".andycraft-*.tmp"))


def test_write_outside_scope_is_rejected(tmp_path: Path) -> None:
    outside = tmp_path.parent / "application.py"
    scope = WriteScope(root=tmp_path, allowed_exact=frozenset({tmp_path / "AGENTS.md"}))
    with pytest.raises(SafetyError):
        apply_writes((plan_write(outside, "bad"),), dry_run=False, scope=scope)


def test_dry_run_delete_reports_change_without_deleting(tmp_path: Path) -> None:
    path = tmp_path / ".cursor" / "rules" / "andycraft-old.mdc"
    path.parent.mkdir(parents=True)
    path.write_text("owned\n", encoding="utf-8")
    scope = WriteScope(root=tmp_path, allowed_prefixes=(tmp_path / ".cursor" / "rules",))

    planned = plan_delete(path)
    applied = apply_deletes((planned,), dry_run=True, scope=scope)

    assert applied[0].changed is True
    assert path.exists()


def test_real_delete_and_missing_file_are_safe(tmp_path: Path) -> None:
    path = tmp_path / ".claude" / "rules" / "andycraft" / "old.md"
    path.parent.mkdir(parents=True)
    path.write_text("owned\n", encoding="utf-8")
    scope = WriteScope(root=tmp_path, allowed_prefixes=(tmp_path / ".claude" / "rules",))

    first = apply_deletes((plan_delete(path),), dry_run=False, scope=scope)
    second = apply_deletes((plan_delete(path),), dry_run=False, scope=scope)

    assert first[0].changed is True
    assert second[0].changed is False
    assert not path.exists()


def test_delete_outside_scope_is_rejected(tmp_path: Path) -> None:
    outside = tmp_path.parent / "important.txt"
    outside.write_text("keep", encoding="utf-8")
    scope = WriteScope(root=tmp_path, allowed_prefixes=(tmp_path / ".cursor",))

    with pytest.raises(SafetyError):
        apply_deletes((plan_delete(outside),), dry_run=False, scope=scope)


def test_invalid_last_write_does_not_modify_first_file(tmp_path: Path) -> None:
    first = tmp_path / "AGENTS.md"
    scope = WriteScope(root=tmp_path, allowed_exact=frozenset({first}))
    writes = (plan_write(first, "change"), plan_write(tmp_path / "private.txt", "no"))

    with pytest.raises(SafetyError):
        apply_writes(writes, dry_run=False, scope=scope)

    assert not first.exists()


def test_invalid_last_delete_keeps_first_file(tmp_path: Path) -> None:
    first = tmp_path / "AGENTS.md"
    first.write_text("keep", encoding="utf-8")
    scope = WriteScope(root=tmp_path, allowed_exact=frozenset({first}))
    deletes = (plan_delete(first), plan_delete(tmp_path / "private.txt"))

    with pytest.raises(SafetyError):
        apply_deletes(deletes, dry_run=False, scope=scope)

    assert first.read_text(encoding="utf-8") == "keep"


@pytest.mark.parametrize("dry_run", [True, False])
def test_exact_path_through_linked_directory_is_rejected(tmp_path: Path, dry_run: bool) -> None:
    root = tmp_path / "project"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    rules = root / ".andycraft"
    rules.symlink_to(outside, target_is_directory=True)
    target = rules / "generated.md"
    victim = outside / "generated.md"
    victim.write_text("keep", encoding="utf-8")
    scope = WriteScope(root=root, allowed_exact=frozenset({target}), allowed_prefixes=(rules,))

    with pytest.raises(SafetyError):
        apply_writes((plan_write(target, "change"),), dry_run=dry_run, scope=scope)
    with pytest.raises(SafetyError):
        apply_deletes((plan_delete(target),), dry_run=dry_run, scope=scope)

    assert victim.read_text(encoding="utf-8") == "keep"


def test_prefix_cannot_be_redirected_to_user_directory_inside_project(tmp_path: Path) -> None:
    private = tmp_path / "user"
    private.mkdir()
    managed = tmp_path / ".cursor" / "rules"
    managed.parent.mkdir()
    managed.symlink_to(private, target_is_directory=True)
    target = managed / "andycraft-000-core.mdc"
    scope = WriteScope(root=tmp_path, allowed_prefixes=(managed,))

    with pytest.raises(SafetyError):
        apply_writes((plan_write(target, "change"),), dry_run=False, scope=scope)

    assert not (private / target.name).exists()


def test_symlink_alias_is_not_an_allowed_target(tmp_path: Path) -> None:
    allowed = tmp_path / "AGENTS.md"
    alias = tmp_path / "unmanaged.md"
    alias.symlink_to(allowed)
    scope = WriteScope(root=tmp_path, allowed_exact=frozenset({allowed}))

    with pytest.raises(SafetyError):
        apply_writes((plan_write(alias, "change"),), dry_run=False, scope=scope)

    assert alias.is_symlink()
    assert not allowed.exists()


def test_link_at_allowed_filename_is_preserved(tmp_path: Path) -> None:
    file = tmp_path / "AGENTS.md"
    original = tmp_path / "user.md"
    original.write_text("keep", encoding="utf-8")
    file.symlink_to(original)
    scope = WriteScope(root=tmp_path, allowed_exact=frozenset({file}))

    with pytest.raises(SafetyError):
        apply_deletes((plan_delete(file),), dry_run=False, scope=scope)

    assert file.is_symlink()
    assert file.read_text(encoding="utf-8") == "keep"


def test_invalid_delete_blocks_all_writes_in_combined_plan(tmp_path: Path) -> None:
    first = tmp_path / "AGENTS.md"
    unmanaged = tmp_path / "private.txt"
    unmanaged.write_text("keep", encoding="utf-8")
    scope = WriteScope(root=tmp_path, allowed_exact=frozenset({first}))

    with pytest.raises(SafetyError):
        apply_plan(
            (plan_write(first, "change"),),
            (plan_delete(unmanaged),),
            dry_run=False,
            scope=scope,
        )

    assert not first.exists()
    assert unmanaged.read_text(encoding="utf-8") == "keep"


@pytest.mark.skipif(sys.platform != "win32", reason="NTFS junctions require Windows")
def test_directory_junction_in_ancestor_is_rejected(tmp_path: Path) -> None:
    import _winapi

    root = tmp_path / "project"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    junction = root / ".github"
    _winapi.CreateJunction(str(outside), str(junction))
    target = junction / "instructions" / "andycraft" / "core.instructions.md"
    scope = WriteScope(root=root, allowed_prefixes=(target.parent,))

    with pytest.raises(SafetyError):
        apply_writes((plan_write(target, "change"),), dry_run=False, scope=scope)

    assert not (outside / "instructions").exists()
