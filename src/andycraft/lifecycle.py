from __future__ import annotations

from pathlib import Path

from andycraft import __version__
from andycraft.adapters.outputs import read_entry
from andycraft.errors import SafetyError
from andycraft.filesystem import (
    WriteScope,
    input_digest,
    plan_delete,
    plan_items,
    plan_write,
)
from andycraft.installation import (
    check_ownership,
    check_snapshot,
    entry_remainder,
    read_lock,
    validate_undo,
)
from andycraft.managed_blocks import is_owned_rule
from andycraft.models import PlannedDelete, PlannedWrite, ProjectManifest, SyncResult
from andycraft.project import ProjectPaths
from andycraft.transactions import apply_project_plan


def _scope(paths: ProjectPaths) -> WriteScope:
    return WriteScope(
        root=paths.root,
        allowed_exact=frozenset(
            {
                paths.manifest,
                paths.generated,
                paths.project_rules,
                paths.codex,
                paths.zed,
                paths.claude,
                paths.gemini,
                paths.legacy_cursor_rule,
                paths.copilot,
            }
        ),
        allowed_prefixes=(
            paths.rules_dir,
            paths.cursor_rules_dir,
            paths.antigravity_native_dir,
            paths.claude_native_dir,
            paths.copilot_native_dir,
        ),
    )


def _plan_managed_root(
    paths: ProjectPaths, path: Path
) -> tuple[PlannedWrite | None, PlannedDelete | None]:
    existing = read_entry(paths.root, path)
    if existing is None:
        return None, None
    cleaned = entry_remainder(paths, path, existing)
    if cleaned == existing:
        return None, None
    if cleaned is None:
        return None, plan_delete(path, original=existing)
    return plan_write(path, cleaned, original=existing), None


def native_rule_patterns(paths: ProjectPaths) -> tuple[tuple[Path, str], ...]:
    return (
        (paths.cursor_rules_dir, paths.layout.cursor_pattern),
        (paths.antigravity_native_dir, paths.layout.antigravity_pattern),
        (paths.claude_native_dir, "*.md"),
        (paths.copilot_native_dir, "*.instructions.md"),
    )


def plan_project_cleanup(
    paths: ProjectPaths,
    *,
    purge: bool,
) -> tuple[tuple[PlannedWrite, ...], tuple[PlannedDelete, ...], tuple[str, ...]]:
    writes: list[PlannedWrite] = []
    deletes: list[PlannedDelete] = []
    warnings: list[str] = []

    for path in (paths.codex, paths.zed, paths.claude, paths.gemini, paths.copilot):
        if path == paths.zed and path.is_dir(follow_symlinks=False):
            continue
        write, delete = _plan_managed_root(paths, path)
        if write is not None:
            writes.append(write)
        if delete is not None:
            deletes.append(delete)

    for directory, pattern in native_rule_patterns(paths):
        if not directory.exists():
            continue
        for path in sorted(directory.glob(pattern)):
            original = read_entry(paths.root, path)
            if is_owned_rule(original):
                deletes.append(plan_delete(path, original=original))
            elif path.name.startswith(f"{paths.layout.native_name}-"):
                warnings.append(f"Skipped file without an AndyCraft ownership marker: {path}")

    old_cursor = read_entry(paths.root, paths.legacy_cursor_rule)
    if is_owned_rule(old_cursor):
        deletes.append(plan_delete(paths.legacy_cursor_rule, original=old_cursor))

    deletes.append(plan_delete(paths.manifest))
    if paths.manifest.is_file():
        deletes.append(plan_delete(paths.generated))
    elif paths.generated.exists():
        warnings.append(f"Kept snapshot without a manifest: {paths.generated}")
    if purge:
        deletes.append(plan_delete(paths.project_rules))

    return tuple(writes), tuple(deletes), tuple(warnings)


def merge_reconfigure_plans(
    cleanup_writes: tuple[PlannedWrite, ...],
    cleanup_deletes: tuple[PlannedDelete, ...],
    new_writes: tuple[PlannedWrite, ...],
    new_deletes: tuple[PlannedDelete, ...],
) -> tuple[tuple[PlannedWrite, ...], tuple[PlannedDelete, ...]]:
    write_by_path = {item.path: item for item in cleanup_writes}
    for item in new_writes:
        write_by_path[item.path] = item

    delete_by_path = {item.path: item for item in cleanup_deletes}
    for deletion in new_deletes:
        delete_by_path[deletion.path] = deletion
    for path in write_by_path:
        delete_by_path.pop(path, None)

    writes = tuple(write_by_path[path] for path in sorted(write_by_path, key=str))
    deletes = tuple(delete_by_path[path] for path in sorted(delete_by_path, key=str))
    return writes, deletes


def uninstall_project(root: Path, *, purge: bool, dry_run: bool) -> SyncResult:
    paths = ProjectPaths(root.resolve())
    writes, deletes, warnings = plan_project_cleanup(paths, purge=purge)
    if paths.manifest.is_file():
        check_snapshot(paths)
    check_ownership(paths, {item.path for item in plan_items(writes, deletes)})
    if paths.manifest.is_file() and read_lock(paths):
        deletes = (*deletes, plan_delete(paths.lock))
        if paths.undo.exists():
            validate_undo(paths)
            deletes = (*deletes, plan_delete(paths.undo))
    scope = _scope(paths)
    applied_writes, applied_deletes = apply_project_plan(
        writes, deletes, dry_run=dry_run, scope=scope
    )
    return SyncResult(
        writes=applied_writes,
        deletes=applied_deletes,
        selected_profiles=(),
        warnings=warnings,
    )


def detected_manifest(
    root: Path,
    *,
    profile: str | None,
    ides: tuple[str, ...] | None,
) -> ProjectManifest:
    import andycraft.sync as sync_module
    from andycraft.detection import detect_project, suggest_profile
    from andycraft.errors import ConfigurationError
    from andycraft.ides import normalize_ides

    detections = detect_project(root.resolve())
    selected = profile or suggest_profile(detections)
    if not selected:
        raise ConfigurationError("Could not infer a safe profile; use --profile NAME")
    selected_ides = normalize_ides(ides, default_all=True)
    return sync_module._manifest_from_detections(
        selected,
        detections,
        ides=selected_ides,
    )


def configure_project(
    root: Path,
    manifest: ProjectManifest,
    *,
    dry_run: bool,
    replace_existing: bool,
    preserve_manifest: bool = False,
) -> SyncResult:
    # Imported lazily to avoid a module import cycle: sync owns the canonical render pipeline.
    import andycraft.sync as sync_module
    from andycraft.ides import normalize_ides
    from andycraft.manifest import render_manifest

    paths = ProjectPaths(root.resolve())
    manifest.rules_version = __version__
    selected_ides = normalize_ides(manifest.ides, default_all=True)
    new_writes, new_deletes = sync_module._render_all(
        paths,
        manifest,
        create_project_file=True,
        ides=selected_ides,
        replace_existing=replace_existing,
    )

    # Full reconfiguration resets stale keys. Targeted edits keep user extensions.
    if not preserve_manifest:
        original = next(item for item in new_writes if item.path == paths.manifest)
        fresh_manifest = plan_write(paths.manifest, render_manifest(manifest, None))
        if fresh_manifest.expected_digest != original.expected_digest:
            raise SafetyError(f"Concurrent modification, review before retrying: {paths.manifest}")
        new_writes = tuple(
            fresh_manifest if item.path == paths.manifest else item for item in new_writes
        )

    warnings: tuple[str, ...] = ()
    if replace_existing:
        cleanup_writes, cleanup_deletes, warnings = plan_project_cleanup(paths, purge=False)
        new_writes, new_deletes = merge_reconfigure_plans(
            cleanup_writes,
            cleanup_deletes,
            new_writes,
            new_deletes,
        )

    applied_writes, applied_deletes = sync_module._apply_rendered(
        paths,
        new_writes,
        new_deletes,
        dry_run=dry_run,
    )
    if not dry_run:
        saved = next(item for item in applied_writes if item.path == paths.manifest)
        manifest.source_digest = (
            input_digest(saved.content) if saved.changed else saved.expected_digest
        )
    return SyncResult(
        writes=applied_writes,
        deletes=applied_deletes,
        selected_profiles=(manifest.profile, *manifest.extra_profiles),
        warnings=warnings,
    )
