"""Local installation receipts and a single, scoped undo step for project updates."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from andycraft.errors import ConfigurationError, SafetyError
from andycraft.filesystem import (
    WriteScope,
    input_digest,
    plan_delete,
    plan_items,
    plan_write,
    read_project_input,
)
from andycraft.managed_blocks import (
    END,
    START,
    is_owned_rule,
    managed_block,
    remove_managed_block,
    upsert_managed_block,
)
from andycraft.manifest import parse_manifest
from andycraft.models import EffectiveRules, PlannedDelete, PlannedWrite, SyncResult
from andycraft.project import CURRENT, ProjectPaths

_LOCK = "andycraft.lock.v1"
_UNDO = "andycraft.rollback.v1"
_MAX_BYTES = 16 * 1024 * 1024


def checksum(value: str) -> str:
    return hashlib.sha256(value.replace("\r\n", "\n").encode()).hexdigest()


def _json(data: object) -> str:
    return json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def _encode(schema: str, data: dict[str, Any]) -> str:
    return _json({"schema": schema, "sha256": checksum(_json(data)), **data})


def _decode(raw: str, schema: str) -> dict[str, Any]:
    try:
        data = json.loads(raw)
        if (
            isinstance(data, dict)
            and data.pop("schema", None) == schema
            and data.pop("sha256", None) == checksum(_json(data))
        ):
            return data
    except (ValueError, RecursionError, UnicodeError) as exc:
        raise ConfigurationError(f"Corrupt {schema}") from exc
    raise ConfigurationError(f"Invalid or modified {schema}. Restore the previous file.")


def read_local(paths: ProjectPaths, path: Path) -> str | None:
    try:
        return read_project_input(paths.root, path, normalize_newlines=False, max_bytes=_MAX_BYTES)
    except FileNotFoundError:
        return None


def _entry(paths: ProjectPaths, path: Path) -> bool:
    return path in (paths.codex, paths.claude, paths.gemini, paths.zed, paths.copilot)


def _part(paths: ProjectPaths, path: Path, text: str | None) -> str | None:
    if _entry(paths, path):
        return managed_block(text or "")
    return text


def _target(paths: ProjectPaths, name: str) -> Path:
    """A project receipt is untrusted. Never grant a new write path from its contents."""
    if not isinstance(name, str) or not re.fullmatch(r"[a-zA-Z0-9._/-]+", name):
        raise SafetyError("Invalid lock target")
    path = paths.root / name
    if not path.is_relative_to(paths.root) or ".." in path.parts:
        raise SafetyError("Unsafe lock target")
    if path.relative_to(paths.root).as_posix() != name:
        raise SafetyError("Non-canonical lock target")
    if _entry(paths, path) or path in (paths.generated, paths.legacy_cursor_rule):
        return path
    for folder, pattern in (
        (paths.claude_native_dir, "*.md"),
        (paths.copilot_native_dir, "*.instructions.md"),
        (paths.cursor_rules_dir, paths.layout.cursor_pattern),
        (paths.antigravity_native_dir, paths.layout.antigravity_pattern),
    ):
        if path.parent == folder and path.match(pattern):
            return path
    raise SafetyError("Unexpected lock target")


def read_lock(paths: ProjectPaths) -> dict[str, Any] | None:
    raw = read_local(paths, paths.lock)
    if raw is None:
        return None
    return _parse_lock(paths, raw)


def _parse_lock(paths: ProjectPaths, raw: str) -> dict[str, Any]:
    data = _decode(raw, _LOCK)
    if not isinstance(data.get("targets"), dict) or not isinstance(data.get("rules"), dict):
        raise ConfigurationError("Invalid lock structure")
    origins = data.get("entry_origins", {})
    if not isinstance(origins, dict):
        raise ConfigurationError("Invalid entry origins")
    for name, digest in origins.items():
        if (
            name not in data["targets"]
            or not _entry(paths, _target(paths, name))
            or not isinstance(digest, str)
            or not re.fullmatch("[a-f0-9]{64}", digest)
        ):
            raise ConfigurationError("Invalid shared file origin")
    for name, digest in data["targets"].items():
        _target(paths, name)
        if not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
            raise ConfigurationError("Invalid lock checksum")
    for rule in data["rules"].values():
        if not isinstance(rule, dict) or not all(
            isinstance(rule.get(k), str) for k in ("version", "sha256", "delivery")
        ):
            raise ConfigurationError("Invalid lock rule")
    return data


def local_changes(paths: ProjectPaths, touched: set[Path] | None = None) -> list[str]:
    previous = read_lock(paths)
    if not previous:
        return []
    changed = []
    for name, digest in previous["targets"].items():
        path = _target(paths, name)
        if touched is not None and path not in touched:
            continue
        raw = read_local(paths, path)
        part = _part(paths, path, raw)
        if part is not None and checksum(part) != digest:
            changed.append(name)
    return changed


def check_ownership(paths: ProjectPaths, touched: set[Path]) -> None:
    if paths.layout != CURRENT:
        return
    conflicts = local_changes(paths, touched)
    if conflicts:
        raise ConfigurationError(
            "Local changes in managed instructions: "
            + ", ".join(conflicts)
            + ". Move edits into project.md or outside the markers, restore the managed "
            "version and retry. Review with andycraft doctor."
        )


def check_snapshot(paths: ProjectPaths) -> None:
    if not paths.lock.exists() and paths.generated.exists():
        original = read_local(paths, paths.generated) or ""
        if not original.replace("\r\n", "\n").startswith(
            (
                "# AI Engineering Rules\nGenerated by airules ",
                "# AndyCraft Engineering Rules\nGenerated by AndyCraft ",
            )
        ):
            raise ConfigurationError("Preserve unrecognized generated.md before proceeding.")


def entry_remainder(paths: ProjectPaths, path: Path, current: str) -> str | None:
    """Only undo a separator when the entire original preamble still matches."""
    remainder = remove_managed_block(current)
    if remainder == current:
        return current
    lock = read_lock(paths) if paths.layout == CURRENT else None
    name = path.relative_to(paths.root).as_posix()
    origin = (lock or {}).get("entry_origins", {}).get(name)
    if remainder == "" and origin == input_digest(""):
        return ""
    if (
        len(remainder) > 1
        and remainder.endswith("\n")
        and current.startswith(remainder + START)
        and origin == input_digest(remainder[:-1])
    ):
        return remainder[:-1]
    return remainder or None


def plan_lock(
    paths: ProjectPaths,
    effective: EffectiveRules,
    writes: Sequence[PlannedWrite],
    deletes: Sequence[PlannedDelete],
    *,
    replace_existing: bool = False,
) -> PlannedWrite:
    previous = read_lock(paths)
    if previous and not paths.manifest.is_file():
        raise ConfigurationError("Orphaned lock file. Recover the manifest before initializing.")
    targets: dict[str, str] = dict(previous["targets"]) if previous and not replace_existing else {}
    prior_origins = (previous or {}).get("entry_origins", {})
    origins = {} if replace_existing else dict(prior_origins)
    names: dict[str, list[str]] = {}
    for item in writes:
        if item.path in (paths.manifest, paths.project_rules):
            continue
        name = item.path.relative_to(paths.root).as_posix()
        part = _part(paths, item.path, item.content)
        if part is not None:
            targets[name] = checksum(part)
            if _entry(paths, item.path):
                # Only empty files and missing final newlines need extra information.
                # Never store the preamble itself or infer its origin from a managed file.
                outside = remove_managed_block(item.content)
                if (not outside and item.expected_digest == input_digest("")) or (
                    outside.endswith("\n")
                    and item.expected_digest == input_digest(outside[:-1])
                ):
                    origins[name] = item.expected_digest
                elif item.expected_digest in (input_digest(None), input_digest(outside)):
                    origins.pop(name, None)
                elif name in prior_origins:
                    origins[name] = prior_origins[name]
            for key in re.findall(r"<!-- source: [^\n]*?; rule: ([\w.-]+) -->", part):
                names.setdefault(key, []).append(name)
    for deletion in deletes:
        name = deletion.path.relative_to(paths.root).as_posix()
        targets.pop(name, None)
        origins.pop(name, None)
    rules = {
        rule.id: {
            "version": rule.version,
            "sources": rule.sources,
            "sha256": checksum(rule.body),
            "delivery": delivery,
            "targets": sorted(set(names.get(rule.id, ()))),
            "selected_by": effective.sources[rule.id],
        }
        for delivery, group in (("persistent", effective.rules), ("on_demand", effective.on_demand))
        for rule in group
    }
    data: dict[str, Any] = {"targets": targets, "rules": rules}
    if origins:
        data["entry_origins"] = origins
    return plan_write(paths.lock, _encode(_LOCK, data))


def validate_undo(paths: ProjectPaths) -> None:
    existing = read_local(paths, paths.undo)
    if existing is not None:
        _decode(existing, _UNDO)


def plan_undo(
    paths: ProjectPaths, writes: Sequence[PlannedWrite], deletes: Sequence[PlannedDelete]
) -> PlannedWrite | None:
    """Only save managed fragments, never the surrounding user text or project.md."""
    if paths.layout != CURRENT:
        return None
    validate_undo(paths)
    if not paths.lock.exists():
        if paths.undo.exists():
            raise ConfigurationError("Orphaned rollback data. Restore the matching lock.")
        return None
    records = {}
    for item in plan_items(writes, deletes):
        if not item.changed or item.path == paths.project_rules:
            continue
        before = _part(paths, item.path, read_local(paths, item.path))
        after = _part(paths, item.path, item.content if isinstance(item, PlannedWrite) else None)
        if before == after:
            continue
        name = item.path.relative_to(paths.root).as_posix()
        records[name] = {
            "previous": before,
            "expected": checksum(after) if after is not None else None,
        }
    if not records:
        return None
    content = _encode(_UNDO, {"files": records})
    if len(content.encode()) > _MAX_BYTES:
        raise ConfigurationError("Rollback data exceeds 16 MiB. Reduce the managed content.")
    return plan_write(paths.undo, content)


def rollback_project(root: Path, *, dry_run: bool) -> SyncResult:
    from andycraft.transactions import apply_project_plan

    paths = ProjectPaths(root.resolve())
    raw = read_local(paths, paths.undo)
    if raw is None or paths.layout != CURRENT or not read_lock(paths):
        raise ConfigurationError("No previous AndyCraft update available")
    records = _decode(raw, _UNDO).get("files")
    if not isinstance(records, dict) or not records:
        raise ConfigurationError("Invalid rollback file list")
    writes: list[PlannedWrite] = []
    deletes = [plan_delete(paths.undo, original=raw)]
    special = {p.relative_to(paths.root).as_posix(): p for p in (paths.manifest, paths.lock)}
    for name, record in records.items():
        path = special.get(name) or _target(paths, name)
        if not isinstance(record, dict) or set(record) != {"previous", "expected"}:
            raise ConfigurationError("Invalid rollback record")
        previous = record["previous"]
        if previous is not None and not isinstance(previous, str):
            raise ConfigurationError("Invalid rollback content")
        current = read_local(paths, path)
        part = _part(paths, path, current)
        if (checksum(part) if part is not None else None) != record["expected"]:
            raise ConfigurationError(f"Local changes since update: {name}. Review before rollback.")
        if path in special.values():
            if not previous:
                raise ConfigurationError("Cannot remove manifest or lock during rollback")
            if path == paths.lock:
                _parse_lock(paths, previous)
            else:
                parse_manifest(previous)
        elif _entry(paths, path):
            if previous is None:
                previous = entry_remainder(paths, path, current) if current is not None else None
            else:
                if managed_block(previous) != previous or not previous.startswith(START):
                    raise SafetyError("Invalid previous managed block")
                previous = upsert_managed_block(
                    current or "", previous.partition(START)[2].partition(END)[0]
                )
        elif path == paths.generated:
            if any(
                text is not None and not text.startswith("# AndyCraft Engineering Rules")
                for text in (current, previous)
            ):
                raise SafetyError("Unrecognized generated file")
        elif any(text is not None and not is_owned_rule(text) for text in (current, previous)):
            raise SafetyError("Cannot roll back a third-party file")
        if previous is None:
            deletes.append(PlannedDelete(path, True, input_digest(current)))
        else:
            writes.append(PlannedWrite(path, previous, current != previous, input_digest(current)))
    scope = WriteScope(paths.root, frozenset(item.path for item in plan_items(writes, deletes)))
    applied, removed = apply_project_plan(writes, deletes, dry_run=dry_run, scope=scope)
    return SyncResult(applied, (), deletes=removed)
