from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from andycraft.errors import ConfigurationError
from andycraft.filesystem import WriteScope, apply_writes, plan_write
from andycraft.ides import IDE_LABELS, normalize_ides
from andycraft.managed_blocks import OWNER, is_owned_rule, upsert_managed_block
from andycraft.models import PlannedWrite, RuleSeverity
from andycraft.precedence import COMPACT_CORE
from andycraft.project import CURRENT, LEGACY
from andycraft.rules import load_rules

GLOBAL_CORE_MODULES = COMPACT_CORE

BOOTSTRAP_IDES = ("codex", "claude", "copilot", "gemini")

_ORDER = (
    RuleSeverity.REQUIRED,
    RuleSeverity.USER_DECISION,
    RuleSeverity.PREFERRED,
    RuleSeverity.CONDITIONAL,
    RuleSeverity.OPTIONAL,
)


@dataclass(frozen=True, slots=True)
class BootstrapResult:
    writes: tuple[PlannedWrite, ...]


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""


def _render_core() -> str:
    rules = load_rules()
    lines = [
        "# Universal AI Engineering Core",
        "",
        "These are cross-project invariants. Project-specific instructions and explicit user "
        "requests take precedence over generic preferences.",
        "",
    ]
    for severity in _ORDER:
        selected = [
            rules[module]
            for module in GLOBAL_CORE_MODULES
            if rules[module].severity is severity
        ]
        if not selected:
            continue
        lines.extend([f"## {severity.name}", ""])
        for rule in selected:
            lines.append(rule.body.rstrip())
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _selected_bootstrap_ides(ides: tuple[str, ...] | None) -> tuple[str, ...]:
    if ides is None:
        return BOOTSTRAP_IDES
    selected = normalize_ides(ides, default_all=False)
    for ide in selected:
        if ide not in BOOTSTRAP_IDES:
            raise ConfigurationError(
                f"{IDE_LABELS[ide]} has no AndyCraft-managed global bootstrap target. "
                f"Use project rules with `andycraft init --ide {ide}` instead."
            )
    return selected


def bootstrap(
    home: Path,
    *,
    codex_home: Path | None,
    dry_run: bool,
    copilot_home: Path | None = None,
    ides: tuple[str, ...] | None = None,
) -> BootstrapResult:
    home = home.resolve()
    codex_dir = codex_home.resolve() if codex_home else home / ".codex"
    copilot_dir = copilot_home.resolve() if copilot_home else home / ".copilot"
    codex = codex_dir / "AGENTS.md"
    claude_rules = home / ".claude" / "rules"
    claude = claude_rules / CURRENT.native_name / "000-core.md"
    gemini = home / ".gemini" / "GEMINI.md"
    copilot = copilot_dir / "copilot-instructions.md"

    core = _render_core()
    selected_ides = _selected_bootstrap_ides(ides)
    writes: list[PlannedWrite] = []
    if "codex" in selected_ides:
        writes.append(plan_write(codex, upsert_managed_block(_read(codex), core)))
    if "claude" in selected_ides:
        legacy = claude_rules / LEGACY.native_name / "000-core.md"
        if not claude.exists() and is_owned_rule(_read(legacy)):
            claude = legacy
        existing_claude = _read(claude)
        if existing_claude and not is_owned_rule(existing_claude):
            raise ConfigurationError(
                f"Claude user rule exists but is not owned by AndyCraft: {claude}"
            )
        writes.append(plan_write(claude, f"{OWNER}\n{core}"))
    if "gemini" in selected_ides:
        writes.append(plan_write(gemini, upsert_managed_block(_read(gemini), core)))
    if "copilot" in selected_ides:
        writes.append(plan_write(copilot, upsert_managed_block(_read(copilot), core)))
    scope = WriteScope(
        root=home,
        allowed_exact=frozenset({codex, claude, gemini, copilot}),
        allowed_prefixes=(codex_dir, copilot_dir, claude.parent),
    )
    applied = apply_writes(tuple(writes), dry_run=dry_run, scope=scope)
    return BootstrapResult(writes=applied)
