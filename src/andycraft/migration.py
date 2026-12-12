"""Explicit, local migration of an existing .ai-rules.toml project."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

from andycraft import __version__
from andycraft.errors import ConfigurationError, SafetyError
from andycraft.filesystem import WriteScope, apply_plan, read_project_input
from andycraft.ides import normalize_ides
from andycraft.lifecycle import (
    merge_reconfigure_plans,
    native_rule_patterns,
    plan_project_cleanup,
)
from andycraft.managed_blocks import END, START, remove_managed_block, upsert_managed_block
from andycraft.manifest import load_manifest
from andycraft.models import PlannedDelete, PlannedWrite, SyncResult
from andycraft.project import CURRENT, LEGACY, ProjectPaths
from andycraft.sync import _render_all, _scope


def _original(root: Path, path: Path) -> str | None:
    try:
        return read_project_input(root, path, normalize_newlines=False)
    except FileNotFoundError:
        return None


def _snapshot(source: ProjectPaths, target: ProjectPaths) -> dict[Path, str | None]:
    """Validate all paths before the cleanup and generation planners inspect them."""
    root = source.root
    candidates = set(_scope(source).allowed_exact | _scope(target).allowed_exact)
    for paths in (source, target):
        for directory, pattern in native_rule_patterns(paths):
            parent = root
            for part in directory.relative_to(root).parts:
                parent /= part
                if parent.is_symlink() or parent.is_junction():
                    raise SafetyError(f"Refusing to migrate linked directory: {parent}")
            candidates.update(directory.glob(pattern))
    return {path: _original(root, path) for path in candidates}


def _preserve_entry(write: PlannedWrite, original: str) -> PlannedWrite:
    # Renderers use normalized newlines. Splice only their block into the raw user text.
    _, marker, tail = write.content.partition(START)
    if marker:
        content = upsert_managed_block(original, tail.partition(END)[0])
    else:
        content = remove_managed_block(original)
    return PlannedWrite(write.path, content, content != original)


def _replace(scope: WriteScope, path: Path, expected: str | None, content: str | None) -> None:
    if _original(scope.root, path) != expected:
        raise SafetyError(f"File changed during migration, review before retrying: {path}")
    if content is None:
        apply_plan((), (PlannedDelete(path, True),), dry_run=False, scope=scope)
    else:
        apply_plan((PlannedWrite(path, content, True),), (), dry_run=False, scope=scope)


def _apply(result: SyncResult, scope: WriteScope, before: Mapping[Path, str | None]) -> None:
    completed: list[tuple[Path, str | None]] = []
    changes: tuple[PlannedWrite | PlannedDelete, ...] = (*result.writes, *result.deletes)
    try:
        for item in changes:
            if item.changed:
                content = item.content if isinstance(item, PlannedWrite) else None
                _replace(scope, item.path, before.get(item.path), content)
                completed.append((item.path, content))
    except BaseException:
        # Never overwrite concurrent user edits. Stop if restoring an original fails,
        # leaving the corresponding new copy available for manual recovery.
        for path, content in reversed(completed):
            _replace(scope, path, content, before.get(path))
        raise


@dataclass(frozen=True, slots=True, repr=False)
class MigrationPlan:
    """Keep the exact preview and its inputs together during confirmation."""

    result: SyncResult
    _scope: WriteScope
    _before: Mapping[Path, str | None]

    def apply(self) -> SyncResult:
        # Do not redetect the layout or regenerate outputs after confirmation.
        root = self._scope.root
        source = ProjectPaths(root, target_layout=LEGACY)
        target = ProjectPaths(root, target_layout=CURRENT)
        try:
            current = _snapshot(source, target)
            apply_plan(self.result.writes, self.result.deletes, dry_run=True, scope=self._scope)
        except (OSError, UnicodeError, SafetyError) as exc:
            raise SafetyError(
                "Cannot verify migration preview. Check files and preview again."
            ) from exc
        for path in sorted(current.keys() | self._before.keys()):
            if (
                path not in current
                or path not in self._before
                or current[path] != self._before[path]
            ):
                raise SafetyError(f"File changed since migration preview: {path}. Preview again.")
        _apply(self.result, self._scope, self._before)
        return self.result


def prepare_migration(root: Path) -> MigrationPlan:
    """Validate a legacy-to-current migration without changing any project files."""
    root = root.resolve()
    source = ProjectPaths(root)
    if source.layout != LEGACY or not source.manifest.is_file():
        raise ConfigurationError(f"Migration requires an existing {LEGACY.manifest}")
    target = ProjectPaths(root, target_layout=CURRENT)
    before = _snapshot(source, target)
    manifest = load_manifest(source.manifest)
    manifest.rules_version = __version__
    old_writes, old_deletes, warnings = plan_project_cleanup(source, purge=True)
    generated = before[source.generated]
    if generated is not None and not generated.replace("\r\n", "\n").startswith(
        (
            "# AI Engineering Rules\nGenerated by airules ",
            "# AndyCraft Engineering Rules\nGenerated by AndyCraft ",
        )
    ):
        old_deletes = tuple(item for item in old_deletes if item.path != source.generated)
        warnings += (f"Kept unrecognized snapshot: {source.generated}",)

    project = before[source.project_rules]
    new_writes, new_deletes = _render_all(
        target,
        manifest,
        create_project_file=project is None,
        ides=normalize_ides(manifest.ides, default_all=True),
        source_paths=source,
    )
    if project is not None:
        new_writes += (PlannedWrite(target.project_rules, project, True),)
    else:
        warnings += (f"Missing {source.project_rules}, creating an onboarding template.",)

    entries = {target.codex, target.claude, target.gemini, target.copilot}
    destinations: tuple[PlannedWrite | PlannedDelete, ...] = (*new_writes, *new_deletes)
    for item in destinations:
        if (
            item.path not in entries
            and item.path != target.legacy_cursor_rule
            and before.get(item.path) is not None
        ):
            raise ConfigurationError(f"Migration destination already exists: {item.path}")

    writes, deletes = merge_reconfigure_plans(old_writes, old_deletes, new_writes, new_deletes)
    writes = tuple(
        _preserve_entry(write, original)
        if write.path in entries and (original := before[write.path]) is not None
        else write
        for write in writes
    )
    # Remove the old user files only after all replacements have succeeded.
    deletes = tuple(
        sorted(
            deletes,
            key=lambda item: (item.path == source.manifest, item.path == source.project_rules),
        )
    )
    result = SyncResult(
        writes=writes,
        deletes=deletes,
        selected_profiles=(manifest.profile, *manifest.extra_profiles),
        warnings=warnings,
    )
    old_scope, new_scope = _scope(source), _scope(target)
    scope = WriteScope(
        root,
        allowed_exact=old_scope.allowed_exact | new_scope.allowed_exact,
        allowed_prefixes=old_scope.allowed_prefixes + new_scope.allowed_prefixes,
    )
    apply_plan(writes, deletes, dry_run=True, scope=scope)
    return MigrationPlan(result, scope, MappingProxyType(before))


def migrate_project(root: Path, *, dry_run: bool) -> SyncResult:
    """Preview or immediately migrate a legacy project without changing agent selection."""
    plan = prepare_migration(root)
    return plan.result if dry_run else plan.apply()
