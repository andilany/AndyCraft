from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from andycraft import __version__
from andycraft.adapters.outputs import measure_context, render_adapters
from andycraft.errors import ConfigurationError
from andycraft.ides import normalize_ides
from andycraft.manifest import load_manifest
from andycraft.models import EffectiveRules, ProjectManifest
from andycraft.precedence import compose_effective_rules
from andycraft.profiles import load_profiles
from andycraft.project import ProjectPaths
from andycraft.project_instructions import PROJECT_INSTRUCTIONS_TEMPLATE, read_project_instructions
from andycraft.rendering import render_generated_rules
from andycraft.rules import load_rules


def project_selection(paths: ProjectPaths) -> tuple[ProjectManifest, EffectiveRules]:
    manifest = load_manifest(paths.manifest)
    return manifest, compose_effective_rules(
        manifest, load_profiles(validate_modules=False), load_rules()
    )


def selected_context(root: Path, module: str) -> str:
    """Only serve catalog IDs selected by the nearest manifest. Never open a supplied path."""
    _, effective = project_selection(ProjectPaths(root.resolve()))
    selected = (*effective.rules, *effective.on_demand)
    if not module:
        return "".join(f"{rule.id}  {rule.title}\n" for rule in selected)
    for rule in selected:
        if rule.id == module:
            return (
                f"{rule.id} ({rule.severity.value}, {effective.sources[module]}, {rule.path})\n"
                "Catalog guidance. Confirm applicability against the project.\n\n" + rule.body
            )
    raise ConfigurationError("Module is not selected. Run `andycraft context` to list IDs.")


def explain_project(root: Path, *, json_output: bool = False) -> str:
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
    rules = [
        {
            "id": rule.id,
            "path": rule.path,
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
                    "agents": {key: asdict(value) for key, value in agents.items()},
                    "rules": rules,
                    "excluded": manifest.exclude_modules,
                    "estimate": "Planned UTF-8 bytes / 4, rounded up. Runtime load unverified.",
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
        lines.append(f"  {ide}: {size.bytes} bytes (~{size.estimated_tokens} tokens)")
    if manifest.max_context_bytes is not None:
        lines.append(f"Per-agent limit: {manifest.max_context_bytes} bytes")
    for item in rules:
        pin = " [pinned]" if item["pinned"] else ""
        lines.append(
            f"{item['delivery']} {item['severity']}  {item['id']}  {item['source']}{pin}  "
            f"{item['body_bytes']} bytes  {item['path']}"
        )
    for module in manifest.exclude_modules:
        lines.append(f"excluded  {module}  manifest:exclude")
    return "\n".join(lines) + "\n"
