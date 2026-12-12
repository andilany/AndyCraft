from __future__ import annotations

from andycraft.adapters.native import group_effective_rules, render_group_markdown
from andycraft.managed_blocks import OWNER, upsert_managed_block
from andycraft.models import EffectiveRules
from andycraft.project import CURRENT, ProjectLayout


def render_copilot(existing: str | None, project_text: str, layout: ProjectLayout = CURRENT) -> str:
    body = f"""# AndyCraft repository instructions

Canonical engineering instructions are provided by `.github/instructions/{layout.native_name}/`.
The project-specific instructions below are sourced from `{layout.project_file}`.

## Project-specific instructions

""" + project_text.rstrip()
    return upsert_managed_block(existing or "", body)


def render_copilot_native(effective: EffectiveRules) -> dict[str, str]:
    rendered: dict[str, str] = {}
    for group in group_effective_rules(effective):
        rendered[f"{group.key}.instructions.md"] = (
            f'---\napplyTo: "**"\n---\n\n{OWNER}\n\n' + render_group_markdown(group, effective)
        )
    return rendered
