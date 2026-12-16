import pytest

from andycraft.errors import ConfigurationError
from andycraft.models import ProfileDefinition
from andycraft.profiles import load_profiles, resolve_profile


def test_ai_app_is_a_language_neutral_extension_of_custom() -> None:
    profiles = load_profiles()
    assert resolve_profile("ai-app", profiles) == (
        *resolve_profile("custom", profiles),
        "ml.llm-integrations",
        "ml.agent-tools",
        "ml.evaluations",
    )


def test_resolve_profile_includes_parent_before_child_modules() -> None:
    profiles = {
        "base": ProfileDefinition("base", "", (), ("core.agent-behavior",)),
        "api": ProfileDefinition("api", "", ("base",), ("backend.fastapi",)),
    }

    assert resolve_profile("api", profiles) == (
        "core.agent-behavior",
        "backend.fastapi",
    )


def test_resolve_profile_rejects_cycles() -> None:
    profiles = {
        "a": ProfileDefinition("a", "", ("b",), ()),
        "b": ProfileDefinition("b", "", ("a",), ()),
    }

    with pytest.raises(ConfigurationError, match="cycle"):
        resolve_profile("a", profiles)


def test_generic_profiles_compose_without_assuming_a_specific_stack() -> None:
    profiles = load_profiles()
    expected = {
        "minimal": "security.baseline",
        "backend": "backend.api-design",
        "frontend": "frontend.api-client",
        "fullstack": "backend.api-design",
        "devops": "infrastructure.ci-cd",
        "ml-ai": "ml.evaluations",
        "security-sensitive": "security.auth",
        "production": "infrastructure.observability",
        "custom": "quality.testing",
    }
    for name, module in expected.items():
        modules = resolve_profile(name, profiles)
        assert module in modules
        assert len(modules) == len(set(modules))
        assert {"security.baseline", "security.secrets"} <= set(modules)
        assert not {"languages.python", "backend.fastapi", "frontend.nextjs"} & set(modules)
    assert set(resolve_profile("fullstack", profiles)) == set(
        resolve_profile("frontend", profiles) + resolve_profile("backend", profiles)
    )
    assert set(resolve_profile("minimal", profiles)) < set(resolve_profile("custom", profiles))
