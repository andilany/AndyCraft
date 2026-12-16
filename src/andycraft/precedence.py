from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import replace
from datetime import date
from itertools import combinations

from andycraft.errors import ConfigurationError
from andycraft.ides import normalize_ides
from andycraft.models import (
    ContextMode,
    EffectiveRules,
    ProfileDefinition,
    ProjectManifest,
    RuleDocument,
    RuleSeverity,
    SelectionMode,
)
from andycraft.profiles import resolve_profile
from andycraft.rules import matches, resolve_pins

REQUIRED_CORE = ("core.agent-behavior", "core.external-actions")
COMPACT_CORE = (
    *REQUIRED_CORE,
    "core.verification",
    "security.baseline",
    "security.secrets",
    "quality.anti-cheating",
)

MANIFEST_MODULES: dict[tuple[str, str], tuple[str, ...]] = {
    ("language", "python"): ("languages.python", "backend.async-python"),
    ("backend", "fastapi"): ("backend.fastapi", "backend.pydantic", "backend.uvicorn-asgi"),
    ("backend", "django"): ("backend.django",),
    ("backend", "django_modern_rest"): ("backend.django-modern-rest",),
    ("backend", "pydantic"): ("backend.pydantic",),
    ("backend", "msgspec"): ("backend.msgspec",),
    ("data", "postgresql"): ("data.postgresql",),
    ("data", "sqlalchemy"): ("data.sqlalchemy",),
    ("data", "alembic"): ("data.alembic",),
    ("data", "django_orm"): ("data.django-orm", "data.django-migrations"),
    ("data", "redis"): ("data.redis",),
    ("data", "mongodb"): ("data.mongodb",),
    ("messaging", "rabbitmq"): ("messaging.rabbitmq",),
    ("messaging", "aio_pika"): ("messaging.aio-pika",),
    ("messaging", "aiormq"): ("messaging.aiormq",),
    ("messaging", "celery"): ("messaging.celery",),
    ("messaging", "kafka"): ("messaging.kafka",),
    ("security", "keycloak"): ("security.keycloak",),
    ("frontend", "nextjs"): ("frontend.nextjs",),
    ("frontend", "react"): ("frontend.react",),
    ("frontend", "typescript"): ("frontend.typescript",),
    ("frontend", "tailwind"): ("frontend.tailwind",),
    ("frontend", "zustand"): ("frontend.zustand",),
    ("frontend", "tanstack_query"): ("frontend.tanstack-query",),
    ("infrastructure", "ci_cd"): ("infrastructure.ci-cd",),
    ("ml", "gpu"): ("ml.gpu-cuda", "ml.vram"),
    ("infrastructure", "docker"): ("infrastructure.docker",),
    ("infrastructure", "compose"): ("infrastructure.docker-compose",),
    ("infrastructure", "kubernetes"): ("infrastructure.kubernetes",),
    ("infrastructure", "helm"): ("infrastructure.helm",),
    ("infrastructure", "caddy"): ("infrastructure.caddy",),
    ("infrastructure", "nginx"): ("infrastructure.nginx",),
}

_SEVERITY_ORDER = {
    RuleSeverity.REQUIRED: 0,
    RuleSeverity.USER_DECISION: 1,
    RuleSeverity.PREFERRED: 2,
    RuleSeverity.CONDITIONAL: 3,
    RuleSeverity.OPTIONAL: 4,
}


def validate_catalog_integrity(
    profiles: Mapping[str, ProfileDefinition],
    rules: Mapping[str, RuleDocument],
) -> None:
    referenced: list[str] = list(REQUIRED_CORE)

    for profile_name in profiles:
        for module in resolve_profile(profile_name, profiles):
            if module not in referenced:
                referenced.append(module)

    for mapped_modules in MANIFEST_MODULES.values():
        for module in mapped_modules:
            if module not in referenced:
                referenced.append(module)

    missing = [module for module in referenced if module not in rules]
    if missing:
        raise ConfigurationError(
            "Canonical rule catalog is incomplete; missing modules: " + ", ".join(missing)
        )


def _instruction(rule: RuleDocument) -> str:
    body = re.sub(r"^# .*\n", "", rule.body)
    return " ".join(body.casefold().split())


def rule_issues(rules: tuple[RuleDocument, ...]) -> list[tuple[str, str]]:
    """Conservative retrieval of review candidates, never a semantic deletion policy."""
    issues = []
    aliases = {
        "verify": "check",
        "validate": "check",
        "credentials": "secrets",
        "retain": "keep",
        "preserve": "keep",
        "modify": "change",
        "remove": "delete",
    }
    words = {}
    for rule in rules:
        if rule.status != "active" or (
            rule.review_after and rule.review_after <= date.today().isoformat()
        ):
            issues.append(("rule_review", f"{rule.id} ({rule.status}), review {rule.review_after}"))
        tokens = re.findall(r"[\w-]+", _instruction(rule))
        words[rule.id] = {
            aliases.get(t, t)
            for t in tokens
            if t
            not in {"a", "an", "the", "and", "or", "to", "of", "for", "in", "do", "should", "must"}
        }
    for a, b in combinations(rules, 2):
        x, y = words[a.id], words[b.id]
        pair = f"{a.id}, {b.id}"
        if b.id in a.conflicts or a.id in b.conflicts:
            issues.append(("rule_conflict", pair))
        elif _instruction(a) == _instruction(b):
            issues.append(("duplicate_rule", pair))
        else:
            neg = {"not", "never", "avoid", "without"}
            common = (x & y) - neg
            if len(common) >= 3 and len(common) >= 0.8 * len((x | y) - neg):
                opposite = bool(x & neg) != bool(y & neg)
                issues.append(("possible_conflict" if opposite else "similar_rules", pair))
    return issues


def _ineligible(rule: RuleDocument, manifest: ProjectManifest, explicit: bool) -> str:
    if rule.status != "active":
        return "status:" + rule.status
    targets = normalize_ides(manifest.ides, default_all=True)
    if "*" not in rule.supported_harnesses and set(targets) - set(rule.supported_harnesses):
        return "incompatible harness for shared instructions"
    if "*" not in rule.supported_models and (
        not manifest.models
        or any(not matches(model, rule.supported_models) for model in manifest.models)
    ):
        return "incompatible or unspecified model"
    if set(targets) <= set(rule.native_behavior) and not explicit:
        return "native behavior in selected harness"
    if rule.activation == "opt_in" and not explicit:
        return "requires explicit opt-in"
    if (
        rule.activation != "always"
        and manifest.scopes
        and "all" not in rule.scopes
        and not (set(rule.scopes) & set(manifest.scopes))
    ):
        return "outside project scope"
    return ""


def compose_effective_rules(
    manifest: ProjectManifest,
    profiles: Mapping[str, ProfileDefinition],
    rules: Mapping[str, RuleDocument],
) -> EffectiveRules:
    rules = resolve_pins(rules, manifest.pins)
    modules: list[str] = []
    sources: dict[str, str] = {}
    excluded = {key: "not selected by profile or stack" for key in rules}

    def add(module: str, source: str) -> None:
        if module not in modules:
            modules.append(module)
            sources[module] = source

    for core in REQUIRED_CORE:
        if core in rules:
            add(core, "core:required")

    for module in resolve_profile(manifest.profile, profiles):
        add(module, f"profile:{manifest.profile}")
    for profile_name in manifest.extra_profiles:
        for module in resolve_profile(profile_name, profiles):
            add(module, f"profile:{profile_name}")

    for (section, key), mapped in MANIFEST_MODULES.items():
        values = getattr(manifest, section)
        if bool(values.get(key, False)):
            for module in mapped:
                add(module, f"manifest:{section}.{key}")

    for module in manifest.include_modules:
        add(module, "manifest:include")
    for module in manifest.always_modules:
        if module in manifest.exclude_modules:
            raise ConfigurationError("A module cannot be in always_modules and exclude_modules")
        add(module, "manifest:always")

    for module in manifest.exclude_modules:
        excluded[module] = "manifest:exclude"
        if module in REQUIRED_CORE:
            raise ConfigurationError(f"Cannot exclude required core module: {module}")
        if module in modules:
            modules.remove(module)
            sources.pop(module, None)

    missing = [module for module in (*modules, *manifest.exclude_modules) if module not in rules]
    if missing:
        raise ConfigurationError(f"Unknown canonical modules: {', '.join(missing)}")

    explicit = set(manifest.always_modules) | set(manifest.include_modules)
    required = set(REQUIRED_CORE) | explicit
    for module, rule in rules.items():
        if module in manifest.exclude_modules:
            continue
        reason = _ineligible(rule, manifest, module in explicit)
        if reason:
            excluded[module] = reason
        if module not in modules:
            continue
        if not reason and module not in required:
            if manifest.selection_mode == SelectionMode.MINIMAL and (
                module not in COMPACT_CORE and rule.category != "security"
            ):
                reason = "minimal mode"
            elif manifest.selection_mode == SelectionMode.CUSTOM and module not in COMPACT_CORE:
                reason = "custom mode"
        if reason:
            if module in required or rule.activation == "always":
                raise ConfigurationError(f"Cannot select {module}: {reason}")
            modules.remove(module)
            sources.pop(module)
            excluded[module] = reason

    # Appending to the queue resolves transitive requirements exactly once.
    for module in modules:
        for dep in rules[module].dependencies:
            if dep in manifest.exclude_modules or _ineligible(
                rules[dep], manifest, dep in explicit
            ):
                raise ConfigurationError(f"Unavailable dependency {dep} required by {module}")
            add(dep, f"dependency:{module}")
            required.add(dep)
    for module in tuple(modules):
        for other in rules[module].supersedes:
            if other in modules:
                if other in required:
                    raise ConfigurationError(f"{module} supersedes required {other}")
                modules.remove(other)
                sources.pop(other)
                excluded[other] = f"superseded by {module}"
    unique: dict[str, str] = {}
    for module in tuple(modules):
        rule = rules[module]
        for conflict in rule.conflicts:
            if conflict in modules:
                raise ConfigurationError(f"Rule conflict: {module} and {conflict}")
        same = unique.setdefault(_instruction(rule), module)
        if same != module:
            if module in required or rule.activation == "always":
                raise ConfigurationError(f"Required rule duplicate: {module} and {same}")
            modules.remove(module)
            sources.pop(module)
            excluded[module] = f"duplicate of {same}"
        else:
            excluded.pop(module)
    original_order = {module: index for index, module in enumerate(modules)}
    if "behavior.progress-updates" in modules:
        progress = rules["behavior.progress-updates"]
        rules[progress.id] = replace(
            progress,
            body=progress.body.replace("{progress_seconds}", str(manifest.progress_seconds)),
        )
    ordered_rules = tuple(
        sorted(
            (rules[module] for module in modules),
            key=lambda item: (_SEVERITY_ORDER[item.severity], original_order[item.id], item.id),
        )
    )
    permanent = set(COMPACT_CORE).union(manifest.always_modules)
    if manifest.context_mode == ContextMode.FULL:
        permanent.update(rule.id for rule in ordered_rules if rule.activation != "on_demand")
    permanent.update(rule.id for rule in ordered_rules if rule.activation == "always")
    if manifest.selection_mode == SelectionMode.STRICT:
        permanent.update(
            rule.id
            for rule in ordered_rules
            if rule.category in {"security", "testing"} and rule.activation == "selected"
        )
    queue = list(permanent.intersection(modules))
    for module in queue:
        for dep in rules[module].dependencies:
            if dep not in permanent:
                permanent.add(dep)
                queue.append(dep)
    return EffectiveRules(
        tuple(module for module in modules if module in permanent),
        tuple(rule for rule in ordered_rules if rule.id in permanent),
        sources,
        on_demand=tuple(rule for rule in ordered_rules if rule.id not in permanent),
        excluded=excluded,
    )
