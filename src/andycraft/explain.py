from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from andycraft import __version__
from andycraft.adapters.outputs import measure_context, render_adapters
from andycraft.errors import ConfigurationError, SafetyError
from andycraft.filesystem import read_project_input
from andycraft.ides import normalize_ides
from andycraft.installation import checksum, read_lock
from andycraft.manifest import load_manifest
from andycraft.models import EffectiveRules, ProjectManifest, RuleDocument
from andycraft.precedence import compose_effective_rules
from andycraft.profiles import load_profiles
from andycraft.project import ProjectPaths
from andycraft.project_instructions import PROJECT_INSTRUCTIONS_TEMPLATE, read_project_instructions
from andycraft.registry_sources import verify_catalog
from andycraft.rendering import render_generated_rules
from andycraft.rules import load_rules


def project_selection(
    paths: ProjectPaths, *, installed_versions: dict[str, str] | None = None
) -> tuple[ProjectManifest, EffectiveRules]:
    verify_catalog()
    manifest = load_manifest(paths.manifest)
    rules = load_rules()
    if installed_versions:
        # A retired or unavailable installation must not hide unrelated subjects.
        history = None
        for key, version in installed_versions.items():
            if key not in rules:
                continue
            if rules[key].version != version:
                if history is None:
                    history = load_rules(history=True)
                if f"{key}@{version}" not in history:
                    continue
            manifest.pins[key] = version
    return manifest, compose_effective_rules(manifest, load_profiles(validate_modules=False), rules)


def _readable_rules(paths: ProjectPaths, module: str = "") -> dict[str, tuple[RuleDocument, str]]:
    """Keep the CLI list, menu and exact reads on the same installed content."""
    lock = read_lock(paths)
    installed = lock["rules"] if lock else {}
    versions = {
        key: entry["version"] for key, entry in installed.items() if not module or key == module
    }
    _, effective = project_selection(paths, installed_versions=versions)
    selected = {}
    for rule in (*effective.rules, *effective.on_demand):
        if module and rule.id != module:
            continue
        if lock:
            entry = installed.get(rule.id)
            if entry is None:
                continue
            if entry["version"] != rule.version or entry["sha256"] != checksum(rule.body):
                if module:
                    raise ConfigurationError(
                        "Rule differs from installation. Review andycraft diff."
                    )
                continue
        selected[rule.id] = (rule, effective.sources[rule.id])
    return selected


def context_topics(paths: ProjectPaths) -> dict[str, str]:
    return {key: rule.title for key, (rule, _) in _readable_rules(paths).items()}


def selected_context(root: Path, module: str) -> str:
    """Only serve catalog IDs selected by the nearest manifest. Never open a supplied path."""
    paths = ProjectPaths(root.resolve())
    if not module:
        return "".join(f"{key}  {title}\n" for key, title in context_topics(paths).items())
    selected = _readable_rules(paths, module)
    if module not in selected:
        raise ConfigurationError("Module is not selected. Run `andycraft context` to list IDs.")
    rule, source = selected[module]
    return (
        f"{rule.id} ({rule.severity.value}, {source}, {rule.path})\n"
        "Catalog guidance. Confirm applicability against the project.\n\n" + rule.body
    )


@dataclass(frozen=True)
class _Overlap:
    total_bullets: int
    matched_bullets: int
    matched_bytes: int
    rules: dict[str, int]


def _instruction_overlap(reference: Path, effective: EffectiveRules) -> _Overlap:
    """Count exact persistent bullet lines once per occurrence in the planned rules."""
    path = reference.absolute()
    try:
        text = read_project_input(path.parent, path, max_bytes=256 * 1024)
    except (OSError, UnicodeError, SafetyError) as exc:
        raise ConfigurationError(
            "Expected one readable, unlinked UTF-8 instruction file up to 256 KiB."
        ) from exc
    existing = set(text.splitlines())
    counts: dict[str, int] = {}
    total = 0
    size = 0
    for rule in effective.rules:
        for line in rule.body.splitlines():
            if not line.startswith("- "):
                continue
            total += 1
            if line in existing:
                counts[rule.id] = counts.get(rule.id, 0) + 1
                size += len(line.encode("utf-8"))
    return _Overlap(total, sum(counts.values()), size, counts)


def explain_project(
    root: Path, *, json_output: bool = False, compare_instructions: Path | None = None
) -> str:
    paths = ProjectPaths(root.resolve())
    manifest, effective = project_selection(paths)
    project_text = read_project_instructions(paths)
    if project_text is None:
        project_text = PROJECT_INSTRUCTIONS_TEMPLATE
    ides = normalize_ides(manifest.ides, default_all=True)
    generated = render_generated_rules(effective, __version__, paths.layout)
    outputs = render_adapters(
        paths, effective, project_text, ides, manifest.context_mode, generated
    )
    agents = measure_context(paths, outputs, generated, project_text)
    overlap = (
        _instruction_overlap(compare_instructions, effective)
        if compare_instructions is not None
        else None
    )
    rules = [
        {
            "id": rule.id,
            "path": rule.path,
            "version": rule.version,
            "version_pin": manifest.pins.get(rule.id),
            "sources": rule.sources,
            "rationale": rule.rationale,
            "source": effective.sources[rule.id],
            "severity": rule.severity.name,
            "delivery": delivery,
            "pinned": rule.id in manifest.always_modules,
            "body_bytes": len(rule.body.encode("utf-8")),
        }
        for delivery, group in (("persistent", effective.rules), ("on_demand", effective.on_demand))
        for rule in group
    ]
    if json_output:
        return (
            json.dumps(
                {
                    "mode": manifest.context_mode,
                    "manifest": paths.layout.manifest,
                    "project": paths.layout.project_file,
                    "max_context_bytes": manifest.max_context_bytes,
                    "max_context_tokens": manifest.max_context_tokens,
                    "selection_mode": manifest.selection_mode,
                    "models": manifest.models,
                    "exclusions": dict(effective.excluded),
                    "agents": {key: asdict(value) for key, value in agents.items()},
                    "rules": rules,
                    "excluded": manifest.exclude_modules,
                    "estimate": "Planned UTF-8 bytes / 4, rounded up. Runtime load unverified.",
                    **({"instruction_overlap": asdict(overlap)} if overlap is not None else {}),
                },
                indent=2,
            )
            + "\n"
        )

    lines = [
        f"Mode: {manifest.context_mode}  Project: {paths.layout.project_file}",
        "Planned inputs including references. Actual agent loading and compliance are unknown.",
    ]
    for ide, size in agents.items():
        lines.append(f"  {ide}: {size.total_bytes} bytes (~{size.total_estimated_tokens} tokens)")
    if overlap is not None:
        lines.append(
            f"{overlap.matched_bullets} of {overlap.total_bullets} persistent bullets match "
            f"({overlap.matched_bytes} UTF-8 bytes excluding line endings). "
            "Actual loading is unknown."
        )
        lines.extend(f"  {name}: {count}" for name, count in overlap.rules.items())
    if manifest.max_context_bytes is not None:
        lines.append(f"Per-agent limit: {manifest.max_context_bytes} bytes")
    if manifest.max_context_tokens is not None:
        lines.append(f"Per-agent limit: ~{manifest.max_context_tokens} tokens")
    for item in rules:
        pin = " [pinned]" if item["pinned"] else ""
        lines.append(
            f"{item['delivery']} {item['severity']}  {item['id']}  {item['source']}{pin}  "
            f"{item['body_bytes']} bytes  {item['path']}"
        )
    for module in manifest.exclude_modules:
        lines.append(f"excluded  {module}  manifest:exclude")
    return "\n".join(lines) + "\n"
