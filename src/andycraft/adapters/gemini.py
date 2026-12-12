from __future__ import annotations

from andycraft.managed_blocks import upsert_managed_block
from andycraft.project import CURRENT, ProjectLayout


def render_gemini(existing: str | None, layout: ProjectLayout = CURRENT) -> str:
    content = f"@./{layout.directory}/generated.md\n@./{layout.project_file}"
    return upsert_managed_block(existing or "", content)
