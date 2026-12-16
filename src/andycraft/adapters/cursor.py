from __future__ import annotations

from andycraft.adapters.native import group_effective_rules, render_group_markdown, shared_guidance
from andycraft.managed_blocks import OWNER
from andycraft.models import EffectiveRules
from andycraft.project import CURRENT, ProjectLayout


def _owned_mdc(description: str, body: str) -> str:
    return (
        "---\n"
        f"description: {description}\n"
        "globs:\n"
        "alwaysApply: true\n"
        "---\n\n"
        f"{OWNER}\n\n"
        f"{body.rstrip()}\n"
    )


def render_cursor_native(
    effective: EffectiveRules,
    project_text: str,
    layout: ProjectLayout = CURRENT,
    *,
    shared: bool = False,
) -> dict[str, str]:
    if shared:
        return {
            f"{layout.native_name}-000-core.mdc": _owned_mdc(
                "AndyCraft shared project instructions", shared_guidance(effective)
            )
        }
    rendered: dict[str, str] = {}
    for group in group_effective_rules(effective):
        rendered[f"{layout.native_name}-{group.key}.mdc"] = _owned_mdc(
            f"AndyCraft {group.title} engineering rules",
            render_group_markdown(group, effective),
        )
    rendered[f"{layout.native_name}-999-project.mdc"] = _owned_mdc(
        f"Project-specific instructions managed through {layout.project_file}",
        project_text,
    )
    return rendered
