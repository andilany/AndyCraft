from __future__ import annotations

import os
import tempfile
from collections.abc import Sequence
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

from andycraft.errors import SafetyError
from andycraft.models import PlannedDelete, PlannedWrite


@dataclass(frozen=True, slots=True)
class WriteScope:
    root: Path
    allowed_exact: frozenset[Path] = frozenset()
    allowed_prefixes: tuple[Path, ...] = ()


def plan_write(path: Path, content: str) -> PlannedWrite:
    try:
        existing = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        existing = None
    return PlannedWrite(path=path, content=content, changed=existing != content)


def _is_allowed(path: Path, scope: WriteScope) -> bool:
    target = path.absolute()
    root = scope.root.absolute()
    if ".." in target.parts:
        return False
    # Only explicit bootstrap files may live outside the root. Resolving the
    # allowlist itself would grant access to whatever a link points at.
    exact = any(target == item.absolute() for item in scope.allowed_exact)
    if not exact and not (
        root in target.parents
        and any(prefix.absolute() in target.parents for prefix in scope.allowed_prefixes)
    ):
        return False
    for part in (target, *target.parents):
        if part.is_symlink() or part.is_junction():
            return False
        if part.exists() and not (part.is_file() if part == target else part.is_dir()):
            return False
        if part == root:
            break
    return True


def read_project_input(
    root: Path, path: Path, *, max_bytes: int | None = None, normalize_newlines: bool = True
) -> str:
    """Keep inputs embedded in generated instructions inside the project."""
    if not _is_allowed(path, WriteScope(root=root, allowed_prefixes=(root,))):
        raise SafetyError(f"Refusing to read linked or non-regular project input: {path}")
    with path.open("rb") as stream:
        if os.fstat(stream.fileno()).st_nlink > 1 or (max_bytes is not None and max_bytes < 0):
            raise SafetyError("Invalid size limit or hard-linked project input")
        data = stream.read() if max_bytes is None else stream.read(max_bytes + 1)
    if (max_bytes is not None and len(data) > max_bytes) or b"\x00" in data:
        raise SafetyError("Project input is oversized or binary")
    text = data.decode("utf-8")
    return text.replace("\r\n", "\n").replace("\r", "\n") if normalize_newlines else text


def _check_destination(item: PlannedWrite | PlannedDelete, scope: WriteScope) -> None:
    if not _is_allowed(item.path, scope):
        action = "write" if isinstance(item, PlannedWrite) else "delete"
        raise SafetyError(f"Refusing to {action} outside allowed AndyCraft paths: {item.path}")


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=".andycraft-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except BaseException:
        with suppress(FileNotFoundError):
            os.unlink(temp_name)
        raise


def apply_writes(
    writes: Sequence[PlannedWrite],
    *,
    dry_run: bool,
    scope: WriteScope,
) -> tuple[PlannedWrite, ...]:
    return apply_plan(writes, (), dry_run=dry_run, scope=scope)[0]


def plan_delete(path: Path) -> PlannedDelete:
    return PlannedDelete(path=path, changed=path.exists())


def apply_deletes(
    deletes: Sequence[PlannedDelete],
    *,
    dry_run: bool,
    scope: WriteScope,
) -> tuple[PlannedDelete, ...]:
    return apply_plan((), deletes, dry_run=dry_run, scope=scope)[1]


def apply_plan(
    writes: Sequence[PlannedWrite],
    deletes: Sequence[PlannedDelete],
    *,
    dry_run: bool,
    scope: WriteScope,
) -> tuple[tuple[PlannedWrite, ...], tuple[PlannedDelete, ...]]:
    """Check all destinations before applying any part of the plan."""
    planned_writes, planned_deletes = tuple(writes), tuple(deletes)
    for write in planned_writes:
        _check_destination(write, scope)
    for delete in planned_deletes:
        _check_destination(delete, scope)
    if not dry_run:
        # A previous operation may have taken time. Recheck just before mutation.
        for write in planned_writes:
            if write.changed:
                _check_destination(write, scope)
                _atomic_write(write.path, write.content)
        for delete in planned_deletes:
            if delete.changed:
                _check_destination(delete, scope)
                with suppress(FileNotFoundError):
                    delete.path.unlink()
    return planned_writes, planned_deletes
