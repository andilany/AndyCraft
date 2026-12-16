from __future__ import annotations

from andycraft.adapters.native import (
    group_effective_rules,
    render_group_markdown,
    render_shared_import,
    shared_guidance,
)
from andycraft.managed_blocks import OWNER, upsert_managed_block
from andycraft.models import EffectiveRules
from andycraft.project import CURRENT, ProjectLayout


def render_claude(
    existing: str | None, layout: ProjectLayout = CURRENT, *, shared: bool = False
) -> str:
    if shared:
        return render_shared_import(existing, "@AGENTS.md")
    content = f"# AndyCraft project instructions\n\n@{layout.project_file}"
    return upsert_managed_block(existing or "", content)


def render_claude_native(effective: EffectiveRules, *, shared: bool = False) -> dict[str, str]:
    if shared:
        return {"000-core.md": f"{OWNER}\n\n{shared_guidance(effective)}\n"}
    rendered: dict[str, str] = {}
    for group in group_effective_rules(effective):
        rendered[f"{group.key}.md"] = (
            f"{OWNER}\n" + render_group_markdown(group, effective)
        )
    return rendered
