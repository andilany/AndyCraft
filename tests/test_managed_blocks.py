import pytest

from andycraft.errors import ConfigurationError
from andycraft.managed_blocks import is_owned_rule, remove_managed_block, upsert_managed_block


@pytest.mark.parametrize("name", ["andycraft", "ai-engineering-rules"])
def test_native_ownership_requires_a_header_line(name: str) -> None:
    marker = f"<!-- {name}:owned -->"
    header = '---\napplyTo: "**"\n---\n'
    assert is_owned_rule(f"{marker}\nbody")
    assert is_owned_rule(f"{header}{marker}\nbody")
    assert is_owned_rule(f"{header}\n{marker}\nbody".replace("\n", "\r\n"))
    assert not is_owned_rule(f"{marker} example")
    assert not is_owned_rule(f"Example\n{marker}\n")
    assert not is_owned_rule(f"{header}# My rule\n\n{marker}\n")
    assert not is_owned_rule(f"---\n{marker}\n")
    assert not is_owned_rule(f"---\n{marker}\n---\nMy rule")


@pytest.mark.parametrize("name", ["andycraft", "ai-engineering-rules"])
@pytest.mark.parametrize("kind", ["start", "end"])
def test_generated_body_cannot_introduce_nested_markers(name: str, kind: str) -> None:
    with pytest.raises(ConfigurationError, match="markers"):
        upsert_managed_block("user text", f"My project\n<!-- {name}:{kind} -->\n")


def test_empty_file_gets_one_managed_block() -> None:
    result = upsert_managed_block("", "generated")
    assert result.count("<!-- andycraft:start -->") == 1
    assert "generated" in result


def test_user_text_is_preserved_around_block() -> None:
    existing = "before\n<!-- andycraft:start -->\nold\n<!-- andycraft:end -->\nafter\n"
    result = upsert_managed_block(existing, "new")
    assert result.startswith("before\n")
    assert result.endswith("after\n")
    assert "old" not in result
    assert "new" in result


def test_legacy_block_can_be_replaced_or_removed_without_touching_user_text() -> None:
    existing = (
        "before\n<!-- ai-engineering-rules:start -->\n"
        "old\n<!-- ai-engineering-rules:end -->\nafter\n"
    )
    updated = upsert_managed_block(existing, "new")
    assert updated == "before\n<!-- andycraft:start -->\nnew\n<!-- andycraft:end -->\nafter\n"
    assert upsert_managed_block(updated, "new") == updated
    assert remove_managed_block(existing) == "before\nafter\n"


def test_removing_crlf_block_preserves_surrounding_line_endings() -> None:
    existing = "before\r\n<!-- andycraft:start -->\r\nold\r\n<!-- andycraft:end -->\r\nafter\r\n"
    assert remove_managed_block(existing) == "before\r\nafter\r\n"


@pytest.mark.parametrize(
    "existing",
    [
        "<!-- ai-engineering-rules:start -->\na\n<!-- ai-engineering-rules:start -->\n",
        "<!-- andycraft:start -->\na\n<!-- andycraft:start -->\n",
        "<!-- andycraft:end -->\na\n<!-- andycraft:start -->",
        "<!-- ai-engineering-rules:start -->\na\n<!-- andycraft:end -->",
        "Example: <!-- andycraft:start -->\nuser text\n<!-- andycraft:end -->",
        "<!-- ai-engineering-rules:start -->\nuser text\n<!-- ai-engineering-rules:end --> tail",
        "<!-- ai-engineering-rules:start --><!-- ai-engineering-rules:end -->\n"
        "<!-- andycraft:start --><!-- andycraft:end -->",
    ],
)
def test_ambiguous_or_malformed_markers_are_rejected(existing: str) -> None:
    with pytest.raises(ConfigurationError, match="markers"):
        upsert_managed_block(existing, "new")
    with pytest.raises(ConfigurationError, match="markers"):
        remove_managed_block(existing)


def test_upsert_is_idempotent() -> None:
    once = upsert_managed_block("user\n", "generated")
    twice = upsert_managed_block(once, "generated")
    assert once == twice


def test_remove_preserves_user_text() -> None:
    existing = upsert_managed_block("before\nafter\n", "generated")
    result = remove_managed_block(existing)
    assert result == "before\nafter\n"
