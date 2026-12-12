from __future__ import annotations

from andycraft.managed_blocks import upsert_managed_block
from andycraft.project import CURRENT, ProjectLayout
from andycraft.project_instructions import PROJECT_INSTRUCTIONS_TEMPLATE


def render_codex(
    existing: str | None,
    layout: ProjectLayout = CURRENT,
    *,
    generated: str | None = None,
    project_text: str = "",
) -> str:
    if generated is not None:
        # A plain Markdown reference does not load its target into the initial prompt.
        content = generated.rstrip()
        if project_text.strip() and project_text != PROJECT_INSTRUCTIONS_TEMPLATE:
            content = f"## Project instructions from `{layout.project_file}`\n\n" + (
                project_text.rstrip() + "\n\n" + content
            )
        return upsert_managed_block(existing or "", content)
    content = (
        "# Shared AndyCraft Rules\n\n"
        f"Read and follow `{layout.directory}/generated.md` and `{layout.project_file}` "
        "before making changes in this repository.\n"
        "Project-specific instructions and explicit user requests take precedence over "
        "generic preferences."
    )
    return upsert_managed_block(existing or "", content)
