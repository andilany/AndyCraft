from __future__ import annotations

import re
from dataclasses import dataclass

from andycraft.managed_blocks import remove_managed_block, upsert_managed_block
from andycraft.models import EffectiveRules, RuleDocument
from andycraft.rendering import CONTEXT_HINT


@dataclass(frozen=True, slots=True)
class NativeRuleGroup:
    key: str
    title: str
    rules: tuple[RuleDocument, ...]


_GROUPS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("000-core", "Core", ("core",)),
    ("100-architecture", "Architecture", ("architecture",)),
    ("200-security-quality", "Security & Quality", ("security", "quality")),
    ("300-language-backend", "Language & Backend", ("languages", "backend")),
    ("400-data-messaging", "Data & Messaging", ("data", "messaging")),
    ("500-frontend", "Frontend", ("frontend",)),
    ("600-ml-infrastructure", "ML & Infrastructure", ("ml", "infrastructure")),
    ("700-workflow", "Workflow", ("behavior", "execution", "context", "documentation")),
    ("800-adaptation", "Agent configuration", ("model", "harness")),
)


def group_effective_rules(effective: EffectiveRules) -> tuple[NativeRuleGroup, ...]:
    groups: list[NativeRuleGroup] = []
    for key, title, prefixes in _GROUPS:
        selected = tuple(
            rule for rule in effective.rules if rule.id.split(".", 1)[0] in prefixes
        )
        if selected:
            groups.append(NativeRuleGroup(key=key, title=title, rules=selected))
    grouped = {rule.id for group in groups for rule in group.rules}
    remaining = tuple(rule for rule in effective.rules if rule.id not in grouped)
    if remaining:
        groups.append(NativeRuleGroup("900-other", "Additional rules", remaining))
    return tuple(groups)


def shared_guidance(effective: EffectiveRules) -> str:
    """Keep a fallback for older native clients that do not preload AGENTS.md."""
    guide = "If the repository instructions are missing from context, read `AGENTS.md`."
    if effective.on_demand:
        guide += " List specialist topics with `andycraft context`."
    return guide


def render_shared_import(existing: str | None, directive: str) -> str:
    """Keep an existing standalone import owned by the user, outside our block."""
    user_text = remove_managed_block(existing or "")
    fence = ""
    for line in user_text.splitlines():
        if fence:
            if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                fence = ""
        elif match := re.match(r" {0,3}(`{3,}|~{3,})", line):
            fence = match[1]
        elif line.rstrip() in ("@AGENTS.md", "@./AGENTS.md"):
            directive = "<!-- Shared instructions imported outside this block. -->"
            break
    return upsert_managed_block(existing or "", directive)


def render_group_markdown(group: NativeRuleGroup, effective: EffectiveRules) -> str:
    lines = [f"# {group.title}", ""]
    if group.key == "000-core" and effective.on_demand:
        lines.extend([CONTEXT_HINT, ""])
    for rule in group.rules:
        source = effective.sources.get(rule.id, "unknown")
        lines.append(f"<!-- source: {source}; rule: {rule.id} -->")
        lines.append(rule.body.rstrip())
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
