"""Short-lived recovery data for project writes. No global or registry writes here."""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Iterator, Sequence
from contextlib import contextmanager, nullcontext
from pathlib import Path
from typing import Any

from andycraft.errors import ConfigurationError, SafetyError
from andycraft.filesystem import (
    WriteScope,
    apply_plan,
    input_digest,
    plan_items,
    read_project_input,
)
from andycraft.installation import (
    _MAX_BYTES,
    _UNDO,
    _decode,
    _encode,
    _entry,
    _parse_lock,
    _target,
    read_local,
)
from andycraft.managed_blocks import is_owned_rule, managed_block, remove_managed_block
from andycraft.manifest import parse_manifest
from andycraft.models import PlannedDelete, PlannedWrite, SyncResult
from andycraft.project import CURRENT, JOURNAL, LEGACY, RECOVERY_HINT, ProjectPaths
from andycraft.project_instructions import PROJECT_INSTRUCTIONS_TEMPLATE

_SCHEMA = "andycraft.transaction.v1"
_BUSY = "Another AndyCraft process is writing this project. Retry when it has finished."


@contextmanager
def writer_lock(root: Path) -> Iterator[None]:
    """Non-blocking OS lock released on termination, including os._exit."""
    if sys.platform == "win32":
        # Exclusive creation never opens an existing file or follows a link.
        # Windows deletes this temporary name when the last handle closes.
        try:
            fd = os.open(
                root / ".andycraft-write.lock",
                os.O_CREAT | os.O_EXCL | os.O_TEMPORARY | os.O_RDWR,
                0o600,
            )
        except FileExistsError as exc:
            raise SafetyError(_BUSY) from exc
    else:
        import fcntl

        fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    try:
        if sys.platform != "win32":
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise SafetyError(_BUSY) from exc
        yield
    finally:
        os.close(fd)


def _record(paths: ProjectPaths, path: Path, old: str | None, new: str | None) -> dict[str, Any]:
    row: dict[str, Any] = {"before": input_digest(old), "after": input_digest(new), "old": old}
    if _entry(paths, path) and old is not None:
        # Store only our block and its original insertion point. In particular,
        # do not duplicate the user's AGENTS.md or other agents' instructions.
        block = managed_block(old) or ""
        outside = remove_managed_block(old)
        remaining = remove_managed_block(new or "")
        if remaining == outside:
            padding = ""
        elif remaining == outside + "\n":
            padding = "\n"
        elif block and old == remaining + "\n" + block and remaining:
            # Uninstall restored a preexisting file without a final newline.
            padding = ""
            row["restore_separator"] = True
        elif not remaining and not outside.strip():
            padding = outside
        else:
            raise SafetyError(f"Unmanaged text would change: {path.name}")
        row.update(old=block, offset=old.index(block), padding=padding)
    return row


def _restore_entry(current: str | None, row: dict[str, Any]) -> str | None:
    text = remove_managed_block(current or "")
    old = row["old"]
    if old is None:
        if text:
            raise SafetyError("Recovery cannot remove user guidance")
        return None
    if not isinstance(old, str) or (old and managed_block(old) != old):
        raise SafetyError("Invalid shared instruction backup")
    position, padding = row.get("offset"), row.get("padding")
    if type(position) is not int or not isinstance(padding, str) or padding.strip():
        raise SafetyError("Invalid shared instruction offset")
    if row.get("restore_separator") is True:
        if padding or not old or not text or position != len(text) + 1:
            raise SafetyError("Invalid removed separator")
        text += "\n"
    if padding:
        if text:
            if padding != "\n" or not text.endswith("\n"):
                raise SafetyError("Invalid shared instruction separator")
            text = text[:-1]
        else:
            text = padding
    if not 0 <= position <= len(text):
        raise SafetyError("Invalid shared instruction offset")
    previous = text[:position] + old + text[position:]
    if (managed_block(previous) or "") != old:
        raise SafetyError("Invalid restored instructions")
    return previous


def _check_file(paths: ProjectPaths, path: Path, text: str | None) -> None:
    if text is None:
        return
    if path == paths.manifest:
        parse_manifest(text)
    elif path == paths.lock:
        _parse_lock(paths, text)
    elif path == paths.undo:
        _decode(text, _UNDO)
    elif path == paths.generated:
        if not text.replace("\r\n", "\n").startswith(
            (
                "# AndyCraft Engineering Rules\nGenerated by AndyCraft ",
                "# AI Engineering Rules\nGenerated by airules ",
            )
        ):
            raise SafetyError("Unrecognized generated file")
    elif not is_owned_rule(text):
        raise SafetyError(f"Cannot recover third-party instructions: {path.name}")


def _destination(root: Path, name: str) -> tuple[ProjectPaths, Path]:
    # Scope is derived from the application's own layouts, never from the journal.
    for layout in (CURRENT, LEGACY):
        paths = ProjectPaths(root, layout)
        special = [paths.manifest, paths.project_rules]
        if layout == CURRENT:
            special.extend([paths.lock, paths.undo])
        for path in special:
            if name == path.relative_to(root).as_posix():
                return paths, path
        try:
            path = _target(paths, name)
        except SafetyError:
            continue
        if name == path.relative_to(root).as_posix():
            return paths, path
    raise SafetyError("Unexpected recovery target")


def _undo_item(
    paths: ProjectPaths, path: Path, row: Any, files: dict[str, Any]
) -> PlannedWrite | PlannedDelete | None:
    if not isinstance(row, dict) or "old" not in row:
        raise ConfigurationError("Invalid recovery record")
    for key in ("before", "after"):
        value = row.get(key)
        if not isinstance(value, str) or not re.fullmatch("absent|[0-9a-f]{64}", value):
            raise ConfigurationError("Invalid recovery checksum")
    old = row["old"]
    if old is not None and (not isinstance(old, str) or "\x00" in old):
        raise ConfigurationError("Invalid recovery content")
    current = read_local(paths, path)
    digest = input_digest(current)
    if digest == row["before"]:
        # Not yet changed, or already restored by a previous interrupted recovery.
        return None
    if digest != row["after"]:
        raise SafetyError(f"Local changes since interruption: {path}. Review before recovery.")
    if _entry(paths, path):
        old = _restore_entry(current, row)
    elif path == paths.project_rules:
        if current is not None:
            # Only a new template or the byte-identical copy in a migration can be undone.
            source = files.get(LEGACY.project_file)
            migrated = (
                paths.layout == CURRENT
                and isinstance(source, dict)
                and source.get("before") == digest
                and source.get("after") == "absent"
            )
            if old is not None or (current != PROJECT_INSTRUCTIONS_TEMPLATE and not migrated):
                raise SafetyError("Cannot replace user-owned project.md")
    else:
        _check_file(paths, path, current)
        _check_file(paths, path, old)
    if input_digest(old) != row["before"]:
        raise SafetyError("Recovery content does not match the previous checksum")
    if old is None:
        return PlannedDelete(path, True, digest)
    return PlannedWrite(path, old, True, digest)


def recover_project(root: Path, *, dry_run: bool) -> SyncResult:
    """Restore a reviewed interrupted operation. Delete its journal last."""
    root = root.resolve()
    journal = root / JOURNAL
    with nullcontext() if dry_run else writer_lock(root):
        try:
            raw = read_project_input(root, journal, max_bytes=_MAX_BYTES, normalize_newlines=False)
        except FileNotFoundError:
            return SyncResult((), ())
        files = _decode(raw, _SCHEMA).get("files")
        if not isinstance(files, dict) or not files:
            raise ConfigurationError("Invalid recovery file list")
        writes: list[PlannedWrite] = []
        deletes: list[PlannedDelete] = []
        allowed = {journal}
        for name, row in files.items():
            paths, path = _destination(root, name)
            if path in allowed:
                raise SafetyError("Duplicate recovery target")
            allowed.add(path)
            item = _undo_item(paths, path, row, files)
            if isinstance(item, PlannedWrite):
                writes.append(item)
            elif item:
                deletes.append(item)
        deletes.append(PlannedDelete(journal, True, input_digest(raw)))
        scope = WriteScope(root, frozenset(allowed))
        applied, removed = apply_plan(writes, deletes, dry_run=dry_run, scope=scope)
        return SyncResult(applied, (), deletes=removed)


def apply_project_plan(
    writes: Sequence[PlannedWrite],
    deletes: Sequence[PlannedDelete],
    *,
    dry_run: bool,
    scope: WriteScope,
) -> tuple[tuple[PlannedWrite, ...], tuple[PlannedDelete, ...]]:
    """Publish a recovery journal before the first replacement, retire it after the last."""
    planned = apply_plan(writes, deletes, dry_run=True, scope=scope)
    if dry_run:
        return planned
    root = scope.root
    journal = root / JOURNAL
    journal_scope = WriteScope(root, frozenset({journal}))
    with writer_lock(root):
        if journal.exists(follow_symlinks=False):
            raise SafetyError(RECOVERY_HINT)
        files = {}
        for item in plan_items(writes, deletes):
            if not item.changed:
                continue
            name = item.path.relative_to(root).as_posix()
            paths, path = _destination(root, name)
            old = read_local(paths, path)
            if input_digest(old) != item.expected_digest:
                raise SafetyError(f"Concurrent modification, review before retrying: {path}")
            new = item.content if isinstance(item, PlannedWrite) else None
            files[name] = _record(paths, path, old, new)
        if not files:
            return apply_plan(writes, deletes, dry_run=False, scope=scope)
        raw = _encode(_SCHEMA, {"files": files})
        if len(raw.encode()) > _MAX_BYTES:
            raise ConfigurationError("Recovery journal exceeds 16 MiB. Reduce the managed content.")
        backup = PlannedWrite(journal, raw, True, input_digest(None))
        cleanup = PlannedDelete(journal, True, input_digest(raw))
        apply_plan((backup,), (), dry_run=False, scope=journal_scope)
        try:
            result = apply_plan(writes, deletes, dry_run=False, scope=scope)
        except BaseException:
            # apply_plan normally compensates all writes. If compensation was
            # interrupted or a file changed independently, retain the journal.
            if all(
                input_digest(read_local(ProjectPaths(root, CURRENT), root / name)) == row["before"]
                for name, row in files.items()
            ):
                apply_plan((), (cleanup,), dry_run=False, scope=journal_scope)
            raise
        apply_plan((), (cleanup,), dry_run=False, scope=journal_scope)
        return result
