from __future__ import annotations

from pathlib import Path

from andycraft import __version__
from andycraft.adapters.outputs import measure_context, render_adapters
from andycraft.errors import AndyCraftError
from andycraft.facts import check_sources
from andycraft.filesystem import read_project_input
from andycraft.ides import AGENTS_MD_IDES, normalize_ides
from andycraft.managed_blocks import is_owned_rule, remove_managed_block
from andycraft.manifest import load_manifest
from andycraft.models import DoctorFinding
from andycraft.precedence import compose_effective_rules, validate_catalog_integrity
from andycraft.profiles import load_profiles
from andycraft.project import ProjectPaths
from andycraft.project_instructions import (
    PROJECT_INSTRUCTIONS_TEMPLATE,
    is_project_incomplete,
    read_project_instructions,
)
from andycraft.rendering import render_generated_rules
from andycraft.rules import load_rules


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def _check_single_adapter(
    findings: list[DoctorFinding],
    *,
    path: Path,
    expected: str,
    code: str,
) -> None:
    if _read(path) != expected:
        findings.append(DoctorFinding("WARN", code, f"Adapter needs sync: {path}"))


def _check_native_adapter(
    findings: list[DoctorFinding],
    *,
    directory: Path,
    expected: dict[str, str],
    pattern: str,
    code_prefix: str,
) -> None:
    expected_paths = {directory / name for name in expected}
    for name, content in expected.items():
        path = directory / name
        current = _read(path)
        if current == content:
            continue
        if current is not None and not is_owned_rule(current):
            findings.append(
                DoctorFinding(
                    "ERROR",
                    f"{code_prefix}_adapter_conflict",
                    f"Native rule exists but is not owned by AndyCraft: {path}",
                )
            )
        else:
            findings.append(
                DoctorFinding(
                    "WARN",
                    f"{code_prefix}_adapter_outdated",
                    f"Native rule needs sync: {path}",
                )
            )
    if directory.exists():
        for path in directory.glob(pattern):
            if path in expected_paths:
                continue
            if is_owned_rule(_read(path)):
                findings.append(
                    DoctorFinding(
                        "WARN",
                        f"{code_prefix}_adapter_stale",
                        f"Stale AndyCraft-owned native rule: {path}",
                    )
                )


def _unselected_adapters(paths: ProjectPaths, selected: tuple[str, ...]) -> list[DoctorFinding]:
    """Overrides and manual manifest edits can leave instructions active in other clients."""
    findings: list[DoctorFinding] = []

    def report(path: Path) -> None:
        findings.append(
            DoctorFinding(
                "WARN",
                "unselected_adapter",
                f"Managed instructions outside the selection: {path.relative_to(paths.root)}. "
                "Review 'andycraft reconfigure --dry-run' or restore the intended selection.",
            )
        )

    entries = (
        (bool(AGENTS_MD_IDES.intersection(selected)), paths.codex),
        ("claude" in selected, paths.claude),
        ("gemini" in selected, paths.gemini),
        ("copilot" in selected, paths.copilot),
    )
    for active, path in entries:
        if not active and path.is_file(follow_symlinks=False):
            text = read_project_input(paths.root, path)
            if text != remove_managed_block(text):
                report(path)

    for ide, directory, pattern in (
        ("cursor", paths.cursor_rules_dir, paths.layout.cursor_pattern),
        ("claude", paths.claude_native_dir, "*.md"),
        ("copilot", paths.copilot_native_dir, "*.instructions.md"),
    ):
        if ide in selected:
            continue
        candidates = sorted(directory.glob(pattern))
        if ide == "cursor" and paths.legacy_cursor_rule.is_file(follow_symlinks=False):
            candidates.append(paths.legacy_cursor_rule)
        for path in candidates:
            if is_owned_rule(read_project_input(paths.root, path)):
                report(path)
                break
    return findings


def doctor_project(root: Path) -> tuple[DoctorFinding, ...]:
    paths = ProjectPaths(root.resolve())
    findings: list[DoctorFinding] = []
    if not paths.manifest.exists():
        return (DoctorFinding("ERROR", "manifest_missing", f"Missing {paths.manifest.name}"),)
    try:
        manifest = load_manifest(paths.manifest)
        project_text = read_project_instructions(paths)
        profiles = load_profiles(validate_modules=False)
        rules = load_rules()
        validate_catalog_integrity(profiles, rules)
        effective = compose_effective_rules(manifest, profiles, rules)
        expected_generated = render_generated_rules(
            effective,
            __version__,
            paths.layout,
        )
    except AndyCraftError as exc:
        return (DoctorFinding("ERROR", "invalid_configuration", str(exc)),)

    current_generated = _read(paths.generated)
    if current_generated is None:
        findings.append(
            DoctorFinding(
                "ERROR",
                "stale_or_missing_generated",
                "Missing generated rules snapshot",
            )
        )
    elif current_generated != expected_generated:
        findings.append(
            DoctorFinding(
                "WARN",
                "generated_content_modified",
                "Generated rules differ from manifest/rule-pack",
            )
        )

    if project_text is None:
        findings.append(
            DoctorFinding(
                "WARN",
                "project_rules_missing",
                f"Missing user-owned {paths.layout.project_file}",
            )
        )
        project_text = PROJECT_INSTRUCTIONS_TEMPLATE
    elif is_project_incomplete(project_text):
        findings.append(
            DoctorFinding(
                "WARN",
                "project_rules_incomplete",
                f"Complete {paths.layout.project_file} with your AI coding agent "
                "and remove the incomplete marker.",
            )
        )

    selected_ides = normalize_ides(manifest.ides, default_all=True)

    findings.extend(check_sources(paths.root, project_text))
    findings.extend(_unselected_adapters(paths, selected_ides))
    outputs = render_adapters(
        paths, effective, project_text, selected_ides, manifest.context_mode, expected_generated
    )
    for output in outputs:
        if output.entry:
            path, text = output.entry
            _check_single_adapter(
                findings, path=path, expected=text, code=f"{output.key}_adapter_outdated"
            )
        if output.native:
            _check_native_adapter(
                findings,
                directory=output.native.directory,
                expected=output.native.files,
                pattern=output.native.pattern,
                code_prefix=output.key,
            )
    if "cursor" in selected_ides and is_owned_rule(_read(paths.legacy_cursor_rule)):
        findings.append(
            DoctorFinding(
                "WARN",
                "cursor_adapter_stale",
                f"Legacy AndyCraft Cursor adapter needs migration: {paths.legacy_cursor_rule}",
            )
        )

    if "codex" in selected_ides and (paths.root / "AGENTS.override.md").is_file():
        findings.append(
            DoctorFinding(
                "WARN",
                "codex_adapter_shadowed",
                "AGENTS.override.md may replace the root AGENTS.md in Codex.",
            )
        )
    if "junie" in selected_ides and (paths.root / ".junie" / "AGENTS.md").is_file():
        findings.append(
            DoctorFinding(
                "WARN",
                "junie_adapter_shadowed",
                "Junie reads .junie/AGENTS.md instead of the root AGENTS.md by default. "
                "Check your Junie guidelines path.",
            )
        )

    if set(manifest.include_modules).intersection(manifest.exclude_modules):
        findings.append(
            DoctorFinding(
                "WARN",
                "module_conflict",
                "Some modules are both included and excluded. Exclusions take precedence.",
            )
        )
    if manifest.max_context_bytes is not None:
        sizes = measure_context(paths, outputs, expected_generated, project_text)
        for ide, size in sizes.items():
            if size.bytes > manifest.max_context_bytes:
                findings.append(
                    DoctorFinding(
                        "WARN",
                        "context_over_budget",
                        f"{ide}: {size.bytes} planned bytes, limit {manifest.max_context_bytes}. "
                        "Review 'andycraft explain --json' before changing the limit.",
                    )
                )

    if not findings:
        findings.append(DoctorFinding("INFO", "healthy", "AndyCraft project state is consistent"))
    return tuple(findings)
