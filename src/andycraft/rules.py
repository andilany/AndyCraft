from __future__ import annotations

import re
import tomllib
from collections.abc import Mapping, Sequence
from datetime import date
from functools import lru_cache

from andycraft.errors import ConfigurationError
from andycraft.ides import SUPPORTED_IDES
from andycraft.models import RuleDocument, RuleSeverity
from andycraft.registry_sources import validate_sources
from andycraft.resources import resource_path

RULE_ID = re.compile(r"[a-z][a-z0-9-]*(?:\.[a-z][a-z0-9-]*)+")
VERSION = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")
STATUSES = {
    "draft",
    "experimental",
    "active",
    "review_required",
    "deprecated",
    "superseded",
    "archived",
}
CATEGORIES = {
    "agent-behavior",
    "task-execution",
    "engineering",
    "security",
    "testing",
    "backend",
    "frontend",
    "devops",
    "git",
    "documentation",
    "context-management",
    "model-adaptation",
    "harness-adaptation",
}
_EVIDENCE = {
    "official": "vendor",
    "research": "research",
    "practice": "practice",
    "community": "hypothesis",
    "project": "project_policy",
}
_LISTS = {
    "scopes",
    "tags",
    "sources",
    "supported_harnesses",
    "supported_models",
    "conflicts",
    "dependencies",
    "supersedes",
    "native_behavior",
}
_STRINGS = {
    "version",
    "id",
    "status",
    "title",
    "description",
    "rationale",
    "category",
    "severity",
    "source_type",
    "evidence_level",
    "activation",
    "last_verified_at",
    "review_after",
}


def matches(selector: str, patterns: Sequence[str]) -> bool:
    return any(selector.startswith(s[:-1]) if s.endswith("*") else selector == s for s in patterns)


def _nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and value.isprintable()


@lru_cache(maxsize=512)
def parse_rule(text: str, path: str, *, strict: bool = False) -> RuleDocument:
    """Standalone legacy snippets remain readable. Catalog entries require the entire schema."""
    if not text.startswith("+++\n"):
        raise ConfigurationError(f"Rule {path} is missing TOML frontmatter")
    raw, sep, body = text[4:].partition("\n+++\n")
    if not sep or not body.strip():
        raise ConfigurationError(f"Rule {path} has invalid frontmatter or an empty body")
    if any(s in body for s in ("\x00", "<!-- andycraft:", "<!-- ai-engineering-rules:")):
        raise ConfigurationError(f"Rule {path} contains reserved markers or binary data")
    try:
        meta = tomllib.loads(raw)
        legacy = not strict and set(meta) <= {"id", "title", "severity", "scopes"}
        if not legacy and set(meta) != _STRINGS | _LISTS:
            raise ValueError(
                f"missing or unexpected keys: {sorted(set(meta) ^ (_STRINGS | _LISTS))}"
            )
        for key in meta:
            if key in _STRINGS and not _nonempty(meta[key]):
                raise ValueError(key)
            if key in _LISTS:
                items = meta[key]
                if not isinstance(items, list) or not all(_nonempty(item) for item in items):
                    raise ValueError(key)
                if len(items) != len(set(items)) or (
                    not items
                    and key
                    in {"scopes", "tags", "sources", "supported_models", "supported_harnesses"}
                ):
                    raise ValueError(key)
                meta[key] = tuple(items)
        if not RULE_ID.fullmatch(meta["id"]):
            raise ValueError("id")
        meta["severity"] = RuleSeverity(meta["severity"])
        meta.setdefault("scopes", ("all",))
        rule = RuleDocument(path=path, body=body.strip() + "\n", **meta)
        if legacy:
            return rule
        if not VERSION.fullmatch(rule.version) or rule.status not in STATUSES:
            raise ValueError("version or status")
        if rule.category not in CATEGORIES or rule.activation not in {
            "selected",
            "always",
            "opt_in",
            "on_demand",
        }:
            raise ValueError("category or activation")
        if _EVIDENCE.get(rule.source_type) != rule.evidence_level:
            raise ValueError("evidence_level does not match source_type")
        if set(rule.supported_harnesses) - {*SUPPORTED_IDES, "*"}:
            raise ValueError("supported_harnesses")
        if set(rule.native_behavior) - set(SUPPORTED_IDES):
            raise ValueError("native_behavior")
        for selector in (*rule.supported_models, *rule.native_behavior):
            if not re.fullmatch(r"[a-zA-Z0-9._:/-]+\*?|\*", selector):
                raise ValueError("selector")
        if any(
            "*" in items and len(items) > 1
            for items in (rule.supported_harnesses, rule.supported_models)
        ):
            raise ValueError("ambiguous wildcard")
        for field in (rule.last_verified_at, rule.review_after):
            if date.fromisoformat(field).isoformat() != field:
                raise ValueError("date")
        if rule.review_after <= rule.last_verified_at:
            raise ValueError("review_after")
        validate_sources({rule.id: rule})
        return rule
    except (KeyError, TypeError, ValueError, RecursionError) as exc:
        raise ConfigurationError(f"Rule {path} has invalid metadata: {exc}") from exc


def validate_relations(rules: Mapping[str, RuleDocument]) -> None:
    for rule in rules.values():
        for other in (*rule.dependencies, *rule.conflicts, *rule.supersedes):
            if other not in rules or other == rule.id:
                raise ConfigurationError(f"Invalid reference from {rule.id} to {other}")
        if set(rule.dependencies).intersection((*rule.conflicts, *rule.supersedes)):
            raise ConfigurationError(f"Dependency conflict for {rule.id}")
    visited: set[str] = set()

    def visit(key: str, stack: tuple[str, ...]) -> None:
        if key in stack:
            raise ConfigurationError("Rule cycle: " + " -> ".join((*stack, key)))
        if key not in visited:
            for other in (*rules[key].dependencies, *rules[key].supersedes):
                visit(other, (*stack, key))
            visited.add(key)

    for name in rules:
        visit(name, ())


def load_rules(*, history: bool = False) -> dict[str, RuleDocument]:
    root = resource_path("rules")
    loaded: dict[str, RuleDocument] = {}
    categories = (item for item in root.iterdir() if item.is_dir())
    for category in sorted(categories, key=lambda p: p.name):
        if (category.name == "history") != history:
            continue
        for item in sorted(
            (entry for entry in category.iterdir() if entry.name.endswith(".md")),
            key=lambda p: p.name,
        ):
            path = f"rules/{category.name}/{item.name}"
            rule = parse_rule(item.read_text(encoding="utf-8"), path, strict=True)
            key = f"{rule.id}@{rule.version}" if history else rule.id
            if history and item.name != f"{key}.md":
                raise ConfigurationError(f"Invalid history filename: {path}")
            if key in loaded:
                raise ConfigurationError(f"Duplicate rule id: {key}")
            loaded[key] = rule
    if not history:
        validate_relations(loaded)
    return loaded


def resolve_pins(
    rules: Mapping[str, RuleDocument], pins: Mapping[str, str]
) -> dict[str, RuleDocument]:
    result = dict(rules)
    if pins:
        history = load_rules(history=True)
        for key, version in pins.items():
            if key not in rules:
                raise ConfigurationError(f"Unknown pin: {key}")
            if rules[key].version != version:
                old = history.get(f"{key}@{version}")
                if not old:
                    raise ConfigurationError(f"Version unavailable offline: {key}@{version}")
                result[key] = old
        validate_relations(result)
    return result
