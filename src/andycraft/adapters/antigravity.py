"""Antigravity discovers immediate .md children with a trigger in YAML frontmatter."""

import json
import re

from andycraft.errors import ConfigurationError
from andycraft.managed_blocks import OWNER
from andycraft.models import EffectiveRules
from andycraft.project import ProjectLayout


def render_antigravity_native(
    effective: EffectiveRules, layout: ProjectLayout
) -> tuple[dict[str, str], dict[str, str]]:
    files: dict[str, str] = {}
    summaries: dict[str, str] = {}
    for rule in effective.on_demand:
        if not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", rule.id):
            raise ConfigurationError(f"Unsafe Antigravity rule identifier: {rule.id!r}")
        name = f"{layout.native_name}-{rule.id}.md"
        description = json.dumps(rule.title, ensure_ascii=False)
        source = effective.sources[rule.id]
        content = (
            f"---\ntrigger: model_decision\ndescription: {description}\n---\n\n"
            f"{OWNER}\n\n<!-- source: {source}; rule: {rule.id} -->\n"
            f"{rule.body.rstrip()}\n"
        )
        if len(content.encode("utf-8")) > 24000:
            raise ConfigurationError(f"Antigravity rule exceeds 24,000 bytes: {rule.id}")
        files[name] = content
        summaries[name] = f"- .agents/rules/{name}: {rule.title}\n"
    return files, summaries
