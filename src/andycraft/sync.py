from __future__ import annotations

from pathlib import Path

from andycraft import __version__
from andycraft.adapters.outputs import render_adapters
from andycraft.detection import detect_project, suggest_extra_profiles, suggest_profile
from andycraft.errors import ConfigurationError
from andycraft.filesystem import (
    WriteScope,
    apply_plan,
    plan_delete,
    plan_write,
)
from andycraft.ides import normalize_ides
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
    SyncResult,
)
from andycraft.precedence import compose_effective_rules, validate_catalog_integrity
from andycraft.profiles import load_profiles
from andycraft.project import ProjectPaths
from andycraft.project_instructions import PROJECT_INSTRUCTIONS_TEMPLATE, read_project_instructions
from andycraft.rendering import render_generated_rules
from andycraft.rules import load_rules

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
    "rabbitmq": ("messaging", "rabbitmq"),
    "aio-pika": ("messaging", "aio_pika"),
    "aiormq": ("messaging", "aiormq"),
    "celery": ("messaging", "celery"),
    "kafka": ("messaging", "kafka"),
    "nextjs": ("frontend", "nextjs"),
    "gpu-cuda": ("ml", "gpu"),
    "docker": ("infrastructure", "docker"),
    "docker-compose": ("infrastructure", "compose"),
    "kubernetes": ("infrastructure", "kubernetes"),
    "helm": ("infrastructure", "helm"),
}


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def _scope(paths: ProjectPaths) -> WriteScope:
    return WriteScope(
        root=paths.root,
        allowed_exact=frozenset(
            {
                paths.manifest,
                paths.generated,
                paths.project_rules,
                paths.codex,
                paths.claude,
                paths.gemini,
                paths.legacy_cursor_rule,
                paths.copilot,
            }
        ),
        allowed_prefixes=(
            paths.rules_dir,
            paths.cursor_rules_dir,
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
        if detection.confidence is DetectionConfidence.NOT_DETECTED:
            continue
        mapping = _DETECTION_MANIFEST_MAP.get(detection.key)
        if mapping is None:
            continue
        section, key = mapping
        values = getattr(manifest, section)
        values[key] = True
    manifest.extra_profiles = list(suggest_extra_profiles(detections, primary=profile))
    return manifest


def _plan_native_files(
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
        existing = _read_text(path)
        if existing is not None and not is_owned_rule(existing):
            raise ConfigurationError(f"{label} rule exists but is not owned by AndyCraft: {path}")
        writes.append(plan_write(path, content))
    if directory.exists():
        for path in directory.glob(pattern):
            if path in expected_paths:
                continue
            if is_owned_rule(_read_text(path)):
                deletes.append(plan_delete(path))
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
            writes.append(plan_write(*output.entry))
        if output.native:
            native_writes, native_deletes = _plan_native_files(
                output.native.directory,
                output.native.files,
                pattern=output.native.pattern,
                label=output.key,
            )
            writes.extend(native_writes)
            deletes.extend(native_deletes)
    if "cursor" in ides and is_owned_rule(_read_text(paths.legacy_cursor_rule)):
        deletes.append(plan_delete(paths.legacy_cursor_rule))
    return writes, deletes


def _render_all(
    paths: ProjectPaths,
    manifest: ProjectManifest,
    *,
    create_project_file: bool,
    ides: tuple[str, ...],
    source_paths: ProjectPaths | None = None,
) -> tuple[tuple[PlannedWrite, ...], tuple[PlannedDelete, ...]]:
    if not paths.manifest.exists() and paths.generated.exists():
        raise ConfigurationError(
            f"Found {paths.generated} without a manifest. Back it up and review before init."
        )
    profiles = load_profiles(validate_modules=False)
    rules = load_rules()
    validate_catalog_integrity(profiles, rules)
    effective = compose_effective_rules(manifest, profiles, rules)
    generated = render_generated_rules(
        effective, manifest.rules_version or __version__, paths.layout
    )
    inputs = source_paths or paths
    project_text = read_project_instructions(inputs)
    if project_text is None:
        project_text = PROJECT_INSTRUCTIONS_TEMPLATE

    writes: list[PlannedWrite] = [
        plan_write(paths.manifest, render_manifest(manifest, _read_text(inputs.manifest))),
        plan_write(paths.generated, generated),
    ]
    adapter_writes, deletes = _render_adapter_files(
        paths, effective, project_text, ides, manifest.context_mode, generated
    )
    writes.extend(adapter_writes)
    if create_project_file and not paths.project_rules.exists():
        writes.append(plan_write(paths.project_rules, PROJECT_INSTRUCTIONS_TEMPLATE))
    return tuple(writes), tuple(deletes)


def _apply_rendered(
    paths: ProjectPaths,
    writes: tuple[PlannedWrite, ...],
    deletes: tuple[PlannedDelete, ...],
    *,
    dry_run: bool,
) -> tuple[tuple[PlannedWrite, ...], tuple[PlannedDelete, ...]]:
    return apply_plan(writes, deletes, dry_run=dry_run, scope=_scope(paths))


def init_project(
    root: Path,
    profile: str | None,
    dry_run: bool,
    ides: tuple[str, ...] | None = None,
    *,
    context_mode: ContextMode = ContextMode.FULL,
) -> SyncResult:
    root = root.resolve()
    paths = ProjectPaths(root)
    detections = detect_project(root)
    selected = profile or suggest_profile(detections)
    if not selected:
        raise ConfigurationError("Could not infer a safe profile; use --profile NAME")
    profiles = load_profiles(validate_modules=False)
    rules = load_rules()
    validate_catalog_integrity(profiles, rules)
    if selected not in profiles:
        raise ConfigurationError(f"Unknown profile: {selected}")
    selected_ides = normalize_ides(ides, default_all=True)
    manifest = _manifest_from_detections(selected, detections, ides=selected_ides)
    manifest.context_mode = context_mode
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
    applied, removed = _apply_rendered(paths, writes, deletes, dry_run=dry_run)
    return SyncResult(
        writes=applied,
        deletes=removed,
        selected_profiles=(manifest.profile, *manifest.extra_profiles),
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
