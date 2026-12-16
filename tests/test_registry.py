from dataclasses import replace
from pathlib import Path

import pytest

from andycraft.errors import ConfigurationError
from andycraft.models import ContextMode, ProfileDefinition, ProjectManifest, SelectionMode
from andycraft.precedence import compose_effective_rules, rule_issues
from andycraft.profiles import load_profiles
from andycraft.rules import load_rules, parse_rule, validate_relations


def test_catalog_is_complete_and_versioned():
    for item in load_rules().values():
        assert item.estimated_tokens > 0
        assert item.sources and item.description and item.rationale
        assert item.last_verified_at < item.review_after
        assert item.version and item.category and item.tags
        assert (
            item.scopes and item.activation and item.supported_models and item.supported_harnesses
        )


@pytest.mark.parametrize(
    "key,value",
    [
        ("status", '"unknown"'),
        ("version", '"v1"'),
        ("sources", '["file:///local"]'),
        ("review_after", '"2020-01-01"'),
        ("dependencies", '"quality.ruff"'),
        ("supported_harnesses", '["unknown"]'),
        ("last_verified_at", '"2026-02-31"'),
        ("tags", "[123]"),
        ("evidence_level", "0"),
        ("id", '"../evil"'),
    ],
)
def test_bad_metadata_is_rejected(key, value):
    path = Path(__file__).parents[1] / "rules/core/verification.md"
    lines = path.read_text(encoding="utf-8").splitlines()
    text = "\n".join(f"{key} = {value}" if line.startswith(key + " =") else line for line in lines)
    with pytest.raises(ConfigurationError):
        parse_rule(text, path.name, strict=True)


def test_dependency_cycle_and_conflict():
    rules = load_rules()
    a, b = "quality.ruff", "quality.pytest"
    rules[a] = replace(rules[a], dependencies=(b,))
    rules[b] = replace(rules[b], dependencies=(a,))
    with pytest.raises(ConfigurationError, match="cycle"):
        validate_relations(rules)
    rules[b] = replace(rules[b], dependencies=(), conflicts=(a,))
    with pytest.raises(ConfigurationError, match="conflict"):
        compose_effective_rules(
            ProjectManifest(profile="base"),
            {"base": ProfileDefinition("base", "", (), (a,))},
            rules,
        )


def test_selection_filters_duplicates_model_harness_and_optional_rules():
    rules = load_rules()
    a, b, c = "quality.ruff", "quality.pytest", "quality.bandit"
    rules[b] = replace(rules[b], body=rules[a].body)
    rules[c] = replace(rules[c], supported_models=("gpt-6.3-astra",))
    rules["backend.fastapi"] = replace(rules["backend.fastapi"], supported_harnesses=("claude",))
    profile = ProfileDefinition(
        "base", "", (), (a, b, c, "backend.fastapi", "execution.task-completion")
    )
    manifest = ProjectManifest(
        profile="base", ides=["codex"], models=["other"], context_mode=ContextMode.COMPACT
    )
    result = compose_effective_rules(manifest, {"base": profile}, rules)
    assert a in result.sources
    assert "duplicate" in result.excluded[b]
    assert "model" in result.excluded[c]
    assert "harness" in result.excluded["backend.fastapi"]
    assert "native" in result.excluded["execution.task-completion"]
    manifest.models = ["gpt-6.3-astra"]
    assert c in compose_effective_rules(manifest, {"base": profile}, rules).sources


def test_scopes_and_lifecycle_avoid_unapproved_rules():
    rules = load_rules()
    a, b = "quality.pytest", "backend.fastapi"
    profiles = {"base": ProfileDefinition("base", "", (), (a, b))}
    manifest = ProjectManifest(profile="base", scopes=["backend"])
    assert "scope" in compose_effective_rules(manifest, profiles, rules).excluded[a]
    for status in (
        "draft",
        "experimental",
        "deprecated",
        "review_required",
        "superseded",
        "archived",
    ):
        rules[b] = replace(rules[b], status=status)
        assert b not in compose_effective_rules(manifest, profiles, rules).sources
        with pytest.raises(ConfigurationError, match=status):
            compose_effective_rules(replace(manifest, always_modules=[b]), profiles, rules)


def test_dependencies_promote_transitively_and_exclusions_block():
    rules = load_rules()
    a, b, c = "quality.pytest", "backend.fastapi", "backend.pydantic"
    rules[a] = replace(rules[a], dependencies=(b,))
    rules[b] = replace(rules[b], dependencies=(c,))
    profiles = {"base": ProfileDefinition("base", "", (), (a,))}
    manifest = ProjectManifest(profile="base", always_modules=[a], context_mode=ContextMode.COMPACT)
    selected = compose_effective_rules(manifest, profiles, rules)
    assert {a, b, c} <= set(selected.modules)
    assert selected.sources[c] == f"dependency:{b}"
    with pytest.raises(ConfigurationError, match="dependency"):
        compose_effective_rules(replace(manifest, exclude_modules=[b]), profiles, rules)


def test_semantic_review_is_advisory_and_stale_dates_are_reported():
    rules = load_rules()
    a = replace(
        rules["quality.ruff"],
        body="Verify user permissions before deployment",
        review_after="2001-01-01",
    )
    b = replace(rules["quality.pytest"], body="Check user permissions before deployment")
    assert {code for code, _ in rule_issues((a, b))} == {"rule_review", "similar_rules"}
    assert any(
        code == "possible_conflict"
        for code, _ in rule_issues((a, replace(b, body="Never " + b.body)))
    )


def test_modes_keep_explicit_requirements_and_strict_adds_security():
    rules, profiles = load_rules(), load_profiles()
    manifest = ProjectManifest(
        profile="security-sensitive",
        context_mode=ContextMode.COMPACT,
        always_modules=["core.documentation"],
    )
    selected = {
        mode: compose_effective_rules(replace(manifest, selection_mode=mode), profiles, rules)
        for mode in SelectionMode
    }
    for config in selected.values():
        assert {"core.documentation", "security.baseline", "security.secrets"} <= set(
            config.modules
        )
    assert "security.rbac" in selected[SelectionMode.STRICT].modules
    assert "security.rbac" not in selected[SelectionMode.BALANCED].modules
    assert "quality.testing" not in selected[SelectionMode.MINIMAL].sources
    assert "security.rbac" not in selected[SelectionMode.CUSTOM].sources
