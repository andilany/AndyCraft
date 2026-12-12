from __future__ import annotations

from andycraft.adapters.native import group_effective_rules, render_group_markdown
from andycraft.managed_blocks import OWNER, upsert_managed_block
from andycraft.models import EffectiveRules
from andycraft.project import CURRENT, ProjectLayout


def render_claude(existing: str | None, layout: ProjectLayout = CURRENT) -> str:
    content = f"# AndyCraft project instructions\n\n@{layout.project_file}"
    return upsert_managed_block(existing or "", content)


def render_claude_native(effective: EffectiveRules) -> dict[str, str]:
    rendered: dict[str, str] = {}
    for group in group_effective_rules(effective):
        rendered[f"{group.key}.md"] = (
            f"{OWNER}\n" + render_group_markdown(group, effective)
        )
    return rendered
