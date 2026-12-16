from __future__ import annotations

from andycraft.adapters.native import render_shared_import
from andycraft.managed_blocks import upsert_managed_block
from andycraft.project import CURRENT, ProjectLayout


def render_gemini(
    existing: str | None, layout: ProjectLayout = CURRENT, *, shared: bool = False
) -> str:
    if shared:
        return render_shared_import(existing, "@./AGENTS.md")
    content = f"@./{layout.directory}/generated.md\n@./{layout.project_file}"
    return upsert_managed_block(existing or "", content)
