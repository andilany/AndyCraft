from __future__ import annotations

from andycraft.adapters.native import group_effective_rules, render_group_markdown, shared_guidance
from andycraft.managed_blocks import OWNER, upsert_managed_block
from andycraft.models import EffectiveRules
from andycraft.project import CURRENT, ProjectLayout


def render_copilot(
    existing: str | None,
    project_text: str,
    layout: ProjectLayout = CURRENT,
    *,
    shared: bool = False,
) -> str:
    if shared:
        return upsert_managed_block(
            existing or "",
            "Use the repository instructions in [AGENTS.md](../AGENTS.md).",
        )
    body = f"""# AndyCraft repository instructions

Canonical engineering instructions are provided by `.github/instructions/{layout.native_name}/`.
The project-specific instructions below are sourced from `{layout.project_file}`.

## Project-specific instructions

""" + project_text.rstrip()
    return upsert_managed_block(existing or "", body)


def render_copilot_native(effective: EffectiveRules, *, shared: bool = False) -> dict[str, str]:
    header = f'---\napplyTo: "**"\n---\n\n{OWNER}\n\n'
    if shared:
        return {"000-core.instructions.md": header + shared_guidance(effective) + "\n"}
    rendered: dict[str, str] = {}
    for group in group_effective_rules(effective):
        rendered[f"{group.key}.instructions.md"] = header + render_group_markdown(group, effective)
    return rendered
