from pathlib import Path

import pytest

from andycraft.errors import ConfigurationError
from andycraft.ides import normalize_ides
from andycraft.manifest import load_manifest, render_manifest
from andycraft.models import ProjectManifest


def test_manifest_round_trip_preserves_comment_and_known_values(tmp_path: Path) -> None:
    source = """# project AI rules
version = 1
profile = "fastapi-backend"
rules_version = "0.1.0"

[language]
python = true

[backend]
fastapi = true
"""
    path = tmp_path / ".andycraft.toml"
    path.write_text(source, encoding="utf-8")

    manifest = load_manifest(path)
    rendered = render_manifest(manifest, existing=source)

    assert manifest.profile == "fastapi-backend"
    assert manifest.language["python"] is True
    assert manifest.backend["fastapi"] is True
    assert "# project AI rules" in rendered
    assert 'profile = "fastapi-backend"' in rendered


def test_manifest_round_trip_persists_ides_in_order(tmp_path: Path) -> None:
    manifest = ProjectManifest(profile="fastapi-backend", ides=["codex", "cursor"])
    rendered = render_manifest(manifest)
    path = tmp_path / ".andycraft.toml"
    path.write_text(rendered, encoding="utf-8")

    loaded = load_manifest(path)

    assert loaded.ides == ["codex", "cursor"]
    assert 'ides = ["codex", "cursor"]' in rendered


def test_manifest_without_ides_is_legacy_and_loads_none(tmp_path: Path) -> None:
    path = tmp_path / ".andycraft.toml"
    path.write_text('version = 1\nprofile = "python-backend"\n', encoding="utf-8")

    manifest = load_manifest(path)

    assert manifest.ides is None


def test_manifest_rejects_explicit_empty_ides(tmp_path: Path) -> None:
    path = tmp_path / ".andycraft.toml"
    path.write_text('version = 1\nprofile = "python-backend"\nides = []\n', encoding="utf-8")

    with pytest.raises(ConfigurationError, match="ides"):
        load_manifest(path)


def test_normalize_ides_deduplicates_and_preserves_order() -> None:
    assert normalize_ides(["Codex", "cursor", "codex"], default_all=False) == (
        "codex",
        "cursor",
    )


def test_normalize_ides_rejects_unknown_value() -> None:
    with pytest.raises(ConfigurationError, match="Supported values"):
        normalize_ides(["vscode"], default_all=False)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("version", "true"),
        ("version", '"1"'),
        ("version", "1.5"),
        ("version", "2"),
        ("version", "[]"),
        ("profile", "42"),
        ("profile", '"  "'),
        ("rules_version", "false"),
        ("ides", '"codex"'),
        ("ides", '["codex", 1]'),
        ("ides", '["private-value"]'),
        ("extra_profiles", "false"),
        ("extra_profiles", '[{}, "private-value"]'),
        ("include_modules", '"private-value"'),
        ("exclude_modules", '[""]'),
        ("language", '["private-value"]'),
        ("backend", '{fastapi = "false"}'),
        ("data", "{redis = 1}"),
        ("messaging", "{celery = []}"),
        ("security", "{keycloak = {}}"),
        ("ml", "{gpu = 1.0}"),
        ("infrastructure", "{docker = 2026-01-02}"),
        ("frontend", '{nextjs = "false"}'),
        ("frontend", "{nextjs = 1}"),
    ],
)
def test_manifest_rejects_invalid_types_without_echoing_values(
    tmp_path: Path, field: str, value: str
) -> None:
    path = tmp_path / ".andycraft.toml"
    path.write_text(f"{field} = {value}\n", encoding="utf-8")

    with pytest.raises(ConfigurationError, match=field) as error:
        load_manifest(path)
    assert "private-value" not in str(error.value)


def test_manifest_preserves_extension_keys_and_frontend_strings(tmp_path: Path) -> None:
    source = """# Legacy project
custom_key = "preserve" # note

[backend]
fastapi = false
extension = "custom" # extension

[frontend]
nextjs = "app-router"
state = "zustand"

[custom_table]
targets = [1, 2]
"""
    path = tmp_path / ".andycraft.toml"
    path.write_text(source, encoding="utf-8")

    manifest = load_manifest(path)
    assert manifest.version == 1
    assert manifest.profile == "python-backend"
    assert manifest.rules_version == ""
    assert manifest.ides is None
    assert manifest.backend["fastapi"] is False
    assert manifest.frontend == {"nextjs": "app-router", "state": "zustand"}
    rendered = render_manifest(manifest, existing=source)
    assert 'custom_key = "preserve" # note' in rendered
    assert 'extension = "custom" # extension' in rendered
    assert 'nextjs = "app-router"' in rendered
    assert "[custom_table]\ntargets = [1, 2]" in rendered


def test_manifest_invalid_toml_error_omits_input(tmp_path: Path) -> None:
    source = "private-value = 1\nprivate-value = 2\n"
    path = tmp_path / ".andycraft.toml"
    path.write_text(source, encoding="utf-8")

    with pytest.raises(ConfigurationError) as error:
        load_manifest(path)
    assert "private-value" not in str(error.value)
    with pytest.raises(ConfigurationError) as error:
        render_manifest(ProjectManifest(), existing=source)
    assert "private-value" not in str(error.value)


def test_manifest_round_trip_preserves_inline_array_comments(tmp_path: Path) -> None:
    source = """ides = [
    "codex", # first
    "cursor", # next
]
include_modules = [
    "ml.llm-integrations", # note
]
"""
    path = tmp_path / ".andycraft.toml"
    path.write_text(source, encoding="utf-8")
    assert source in render_manifest(load_manifest(path), existing=source)
