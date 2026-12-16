from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from andycraft import __version__
from andycraft.adapters.outputs import read_entry, render_adapters
from andycraft.detection import detect_project, suggest_extra_profiles, suggest_profile
from andycraft.errors import ConfigurationError, SafetyError
from andycraft.filesystem import (
    WriteScope,
    input_digest,
    plan_delete,
    plan_items,
    plan_write,
)
from andycraft.ides import normalize_ides
from andycraft.installation import (
    check_ownership,
    check_snapshot,
    local_changes,
    plan_lock,
    plan_undo,
)
from andycraft.managed_blocks import is_owned_rule
from andycraft.manifest import load_manifest, render_manifest
from andycraft.models import (
    ContextMode,
    Detection,
    DetectionConfidence,
    EffectiveRules,
    PlannedDelete,
    PlannedWrite,
    ProjectManifest,
    SelectionMode,
    SyncResult,
)
from andycraft.precedence import compose_effective_rules, validate_catalog_integrity
from andycraft.profiles import load_profiles
from andycraft.project import CURRENT, ProjectPaths
from andycraft.project_instructions import PROJECT_INSTRUCTIONS_TEMPLATE
from andycraft.registry_sources import verify_catalog
from andycraft.rendering import render_generated_rules
from andycraft.rules import load_rules
from andycraft.transactions import apply_project_plan

_DETECTION_MANIFEST_MAP: dict[str, tuple[str, str]] = {
    "python": ("language", "python"),
    "fastapi": ("backend", "fastapi"),
    "django": ("backend", "django"),
    "django-modern-rest": ("backend", "django_modern_rest"),
    "pydantic": ("backend", "pydantic"),
    "msgspec": ("backend", "msgspec"),
    "postgresql": ("data", "postgresql"),
    "sqlalchemy": ("data", "sqlalchemy"),
    "alembic": ("data", "alembic"),
    "redis": ("data", "redis"),
    "mongodb": ("data", "mongodb"),
    "rabbitmq": ("messaging", "rabbitmq"),
    "aio-pika": ("messaging", "aio_pika"),
    "aiormq": ("messaging", "aiormq"),
    "celery": ("messaging", "celery"),
    "kafka": ("messaging", "kafka"),
    "nextjs": ("frontend", "nextjs"),
    "react": ("frontend", "react"),
    "typescript": ("frontend", "typescript"),
    "tailwind": ("frontend", "tailwind"),
    "zustand": ("frontend", "zustand"),
    "tanstack-query": ("frontend", "tanstack_query"),
    "gpu-cuda": ("ml", "gpu"),
    "ci-cd": ("infrastructure", "ci_cd"),
    "docker": ("infrastructure", "docker"),
    "docker-compose": ("infrastructure", "compose"),
    "kubernetes": ("infrastructure", "kubernetes"),
    "helm": ("infrastructure", "helm"),
}


def _scope(paths: ProjectPaths) -> WriteScope:
    return WriteScope(
        root=paths.root,
        allowed_exact=frozenset(
            {
                paths.manifest,
                paths.lock,
                paths.undo,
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


def _manifest_from_detections(
    profile: str,
    detections: tuple[Detection, ...],
    *,
    ides: tuple[str, ...],
) -> ProjectManifest:
    manifest = ProjectManifest(profile=profile, rules_version=__version__, ides=list(ides))
    for detection in detections:
        if detection.confidence is not DetectionConfidence.DETECTED:
            continue
        mapping = _DETECTION_MANIFEST_MAP.get(detection.key)
        if mapping is None:
            continue
        section, key = mapping
        values = getattr(manifest, section)
        values[key] = True
    manifest.extra_profiles = list(suggest_extra_profiles(detections, primary=profile))
    if "ml-gpu-service" in manifest.extra_profiles and not manifest.ml.get("gpu"):
        manifest.extra_profiles[manifest.extra_profiles.index("ml-gpu-service")] = "ml-ai"
    return manifest


def _plan_native_files(
    root: Path,
    directory: Path,
    expected: dict[str, str],
    *,
    pattern: str,
    label: str,
) -> tuple[list[PlannedWrite], list[PlannedDelete]]:
    writes: list[PlannedWrite] = []
    deletes: list[PlannedDelete] = []
    expected_paths = {directory / name for name in expected}
    for name, content in expected.items():
        path = directory / name
        existing = read_entry(root, path)
        if existing is not None and not is_owned_rule(existing):
            raise ConfigurationError(f"{label} rule exists but is not owned by AndyCraft: {path}")
        writes.append(
            PlannedWrite(
                path,
                content,
                existing is None or existing.replace("\r\n", "\n") != content,
                input_digest(existing),
            )
        )
    if directory.exists():
        for path in directory.glob(pattern):
            if path in expected_paths:
                continue
            original = read_entry(root, path)
            if is_owned_rule(original):
                deletes.append(plan_delete(path, original=original))
    return writes, deletes


def _render_adapter_files(
    paths: ProjectPaths,
    effective: EffectiveRules,
    project_text: str,
    ides: tuple[str, ...],
    mode: ContextMode,
    generated: str,
) -> tuple[list[PlannedWrite], list[PlannedDelete]]:
    writes: list[PlannedWrite] = []
    deletes: list[PlannedDelete] = []

    for output in render_adapters(paths, effective, project_text, ides, mode, generated):
        if output.entry:
            path, text = output.entry
            changed = read_entry(paths.root, path) != text
            writes.append(PlannedWrite(path, text, changed, output.entry_digest))
        if output.native:
            native_writes, native_deletes = _plan_native_files(
                paths.root,
                output.native.directory,
                output.native.files,
                pattern=output.native.pattern,
                label=output.key,
            )
            writes.extend(native_writes)
            deletes.extend(native_deletes)
    if "cursor" in ides:
        old_cursor = read_entry(paths.root, paths.legacy_cursor_rule)
        if is_owned_rule(old_cursor):
            deletes.append(plan_delete(paths.legacy_cursor_rule, original=old_cursor))
    return writes, deletes


def _render_all(
    paths: ProjectPaths,
    manifest: ProjectManifest,
    *,
    create_project_file: bool,
    ides: tuple[str, ...],
    source_paths: ProjectPaths | None = None,
    replace_existing: bool = False,
) -> tuple[tuple[PlannedWrite, ...], tuple[PlannedDelete, ...]]:
    if not paths.manifest.exists() and paths.generated.exists():
        raise ConfigurationError(
            f"Found {paths.generated} without a manifest. Back it up and review before init."
        )
    check_snapshot(paths)
    verify_catalog()
    profiles = load_profiles(validate_modules=False)
    rules = load_rules()
    validate_catalog_integrity(profiles, rules)
    effective = compose_effective_rules(replace(manifest, ides=list(ides)), profiles, rules)
    generated = render_generated_rules(
        effective, manifest.rules_version or __version__, paths.layout
    )
    inputs = source_paths or paths
    project_raw = read_entry(inputs.root, inputs.project_rules)
    project_text = (
        PROJECT_INSTRUCTIONS_TEMPLATE
        if project_raw is None
        else project_raw.replace("\r\n", "\n").replace("\r", "\n")
    )
    existing = read_entry(inputs.root, inputs.manifest)
    if manifest.source_digest is not None and input_digest(existing) != manifest.source_digest:
        raise SafetyError(f"Concurrent modification, review before retrying: {inputs.manifest}")
    normalized = (
        existing.replace("\r\n", "\n").replace("\r", "\n") if existing is not None else None
    )
    rendered = render_manifest(manifest, normalized)

    writes: list[PlannedWrite] = [
        PlannedWrite(
            paths.manifest,
            rendered,
            source_paths is not None or rendered != normalized,
            input_digest(None if source_paths else existing),
        ),
        plan_write(paths.generated, generated),
    ]
    adapter_writes, deletes = _render_adapter_files(
        paths, effective, project_text, ides, manifest.context_mode, generated
    )
    writes.extend(adapter_writes)
    if create_project_file and project_raw is None:
        writes.append(
            PlannedWrite(
                paths.project_rules, PROJECT_INSTRUCTIONS_TEMPLATE, True, input_digest(None)
            )
        )
    elif source_paths is None:
        # A read-only input must still match the version used for all rendered outputs.
        writes.append(
            PlannedWrite(paths.project_rules, project_raw or "", False, input_digest(project_raw))
        )
    if paths.layout == CURRENT:
        writes.append(
            plan_lock(paths, effective, writes, deletes, replace_existing=replace_existing)
        )
    return tuple(writes), tuple(deletes)


def _apply_rendered(
    paths: ProjectPaths,
    writes: tuple[PlannedWrite, ...],
    deletes: tuple[PlannedDelete, ...],
    *,
    dry_run: bool,
    restore_managed: bool = False,
) -> tuple[tuple[PlannedWrite, ...], tuple[PlannedDelete, ...]]:
    if not restore_managed:
        check_ownership(paths, {item.path for item in plan_items(writes, deletes)})
    backup = plan_undo(paths, writes, deletes)
    if backup:
        writes = (*writes, backup)
    return apply_project_plan(writes, deletes, dry_run=dry_run, scope=_scope(paths))


def init_project(
    root: Path,
    profile: str | None,
    dry_run: bool,
    ides: tuple[str, ...] | None = None,
    *,
    context_mode: ContextMode = ContextMode.FULL,
    models: tuple[str, ...] = (),
    selection_mode: SelectionMode = SelectionMode.BALANCED,
    max_context_tokens: int | None = None,
    progress_seconds: int = 60,
    extra_profiles: tuple[str, ...] = (),
    scopes: tuple[str, ...] = (),
) -> SyncResult:
    root = root.resolve()
    paths = ProjectPaths(root)
    detections = detect_project(root)
    if paths.manifest.exists():
        existing = load_manifest(paths.manifest)
        if (
            (profile and existing.profile != profile)
            or (
                ides
                and normalize_ides(ides, default_all=True)
                != normalize_ides(existing.ides, default_all=True)
            )
            or (models and list(models) != existing.models)
            or (scopes and list(scopes) != existing.scopes)
            or set(extra_profiles) - set(existing.extra_profiles)
            or (
                max_context_tokens is not None and max_context_tokens != existing.max_context_tokens
            )
            or (progress_seconds != 60 and progress_seconds != existing.progress_seconds)
            or (
                selection_mode != SelectionMode.BALANCED
                and selection_mode != existing.selection_mode
            )
        ):
            raise ConfigurationError("Different settings. Review andycraft reconfigure.")
        return sync_project(root, dry_run)
    selected = profile or suggest_profile(detections) or "minimal"
    profiles = load_profiles(validate_modules=False)
    rules = load_rules()
    validate_catalog_integrity(profiles, rules)
    if selected not in profiles:
        raise ConfigurationError(f"Unknown profile: {selected}")
    selected_ides = normalize_ides(ides, default_all=True)
    manifest = _manifest_from_detections(selected, detections, ides=selected_ides)
    manifest.context_mode = context_mode
    manifest.models = list(models)
    manifest.scopes = list(scopes)
    manifest.extra_profiles = list(dict.fromkeys((*manifest.extra_profiles, *extra_profiles)))
    manifest.selection_mode = selection_mode
    manifest.max_context_tokens = max_context_tokens
    manifest.progress_seconds = progress_seconds
    writes, deletes = _render_all(
        paths,
        manifest,
        create_project_file=True,
        ides=selected_ides,
    )
    applied, removed = _apply_rendered(paths, writes, deletes, dry_run=dry_run)
    return SyncResult(
        writes=applied,
        deletes=removed,
        selected_profiles=(manifest.profile, *manifest.extra_profiles),
        detections=detections,
    )


def sync_project(
    root: Path,
    dry_run: bool,
    ides: tuple[str, ...] | None = None,
    *,
    restore_managed: bool = False,
) -> SyncResult:
    root = root.resolve()
    paths = ProjectPaths(root)
    if not paths.manifest.exists():
        raise ConfigurationError("Project is not initialized; run `andycraft init`")
    manifest = load_manifest(paths.manifest)
    manifest.rules_version = __version__
    selected_ides = normalize_ides(ides if ides is not None else manifest.ides, default_all=True)
    writes, deletes = _render_all(
        paths,
        manifest,
        create_project_file=False,
        ides=selected_ides,
    )
    conflicts = (
        local_changes(paths, {item.path for item in plan_items(writes, deletes)}) if dry_run else []
    )
    applied, removed = _apply_rendered(
        paths, writes, deletes, dry_run=dry_run, restore_managed=dry_run or restore_managed
    )
    return SyncResult(
        writes=applied,
        deletes=removed,
        selected_profiles=(manifest.profile, *manifest.extra_profiles),
        warnings=tuple(f"Local managed edits will be replaced in {name}" for name in conflicts),
    )


def add_selection(root: Path, selection: str, dry_run: bool) -> SyncResult:
    root = root.resolve()
    paths = ProjectPaths(root)
    manifest = load_manifest(paths.manifest)
    profiles = load_profiles(validate_modules=False)
    rules = load_rules()
    validate_catalog_integrity(profiles, rules)
    if selection in profiles:
        if selection != manifest.profile and selection not in manifest.extra_profiles:
            manifest.extra_profiles.append(selection)
    elif selection in rules:
        if selection not in manifest.include_modules:
            manifest.include_modules.append(selection)
    else:
        raise ConfigurationError(f"Unknown profile or rule: {selection}")
    manifest.rules_version = __version__
    selected_ides = normalize_ides(manifest.ides, default_all=True)
    writes, deletes = _render_all(
        paths,
        manifest,
        create_project_file=False,
        ides=selected_ides,
    )
    applied, removed = _apply_rendered(paths, writes, deletes, dry_run=dry_run)
    return SyncResult(
        writes=applied,
        deletes=removed,
        selected_profiles=(manifest.profile, *manifest.extra_profiles),
    )
