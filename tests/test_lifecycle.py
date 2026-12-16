from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from andycraft.installation import rollback_project
from andycraft.lifecycle import configure_project, uninstall_project
from andycraft.manifest import load_manifest
from andycraft.sync import init_project, sync_project
from andycraft.wizard import WizardSelection, build_manifest

FIXTURE = Path(__file__).parent / "fixtures" / "projects" / "fastapi"


def copy_fixture(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    shutil.copytree(FIXTURE, root)
    return root


@pytest.mark.parametrize("original", [b"", b" \t\r\n", b"Keep\r\nlast line", b"  "])
def test_uninstall_restores_exact_shared_files(tmp_path: Path, original: bytes) -> None:
    agents = tmp_path / "AGENTS.md"
    agents.write_bytes(original)
    init_project(tmp_path, "minimal", False, ("codex",))
    assert not sync_project(tmp_path, dry_run=False).changed
    before = agents.read_bytes()
    uninstall_project(tmp_path, purge=False, dry_run=True)
    assert agents.read_bytes() == before
    uninstall_project(tmp_path, purge=False, dry_run=False)
    assert agents.is_file()
    assert agents.read_bytes() == original


@pytest.mark.parametrize("original", [b"", b"Keep this"])
def test_rollback_new_adapter_restores_user_file(tmp_path: Path, original: bytes) -> None:
    init_project(tmp_path, "minimal", False, ("cursor",))
    agents = tmp_path / "AGENTS.md"
    agents.write_bytes(original)
    manifest = load_manifest(tmp_path / ".andycraft.toml")
    manifest.ides.append("codex")
    configure_project(tmp_path, manifest, dry_run=False, replace_existing=True)
    rollback_project(tmp_path, dry_run=False)
    assert agents.read_bytes() == original


def test_uninstall_never_trims_edited_user_text(tmp_path: Path) -> None:
    agents = tmp_path / "AGENTS.md"
    agents.write_bytes(b"Keep")
    init_project(tmp_path, "minimal", False, ("codex",))
    agents.write_bytes(agents.read_bytes().replace(b"Keep\n", b"Other\n", 1))
    sync_project(tmp_path, dry_run=False)
    uninstall_project(tmp_path, purge=False, dry_run=False)
    assert agents.read_bytes() == b"Other\n"


def test_reinstalled_block_does_not_inherit_previous_separator(tmp_path: Path) -> None:
    agents = tmp_path / "AGENTS.md"
    agents.write_bytes(b"Keep")
    init_project(tmp_path, "minimal", False, ("codex",))
    agents.write_bytes(b"Keep\n")
    sync_project(tmp_path, dry_run=False)
    uninstall_project(tmp_path, purge=False, dry_run=False)
    assert agents.read_bytes() == b"Keep\n"


def test_uninstall_preserves_project_rules_and_unrelated_content(tmp_path: Path) -> None:
    root = copy_fixture(tmp_path)
    init_project(root, profile="fastapi-backend", dry_run=False, ides=("codex", "cursor"))
    project_rules = root / ".andycraft" / "project.md"
    project_rules.write_text("User-specific constraint.\n", encoding="utf-8")
    agents = root / "AGENTS.md"
    agents.write_text("User preface.\n" + agents.read_text(encoding="utf-8"), encoding="utf-8")
    foreign_cursor = root / ".cursor" / "rules" / "team.mdc"
    foreign_cursor.write_text("user owned\n", encoding="utf-8")

    preview = uninstall_project(root, purge=False, dry_run=True)
    assert (root / ".andycraft.toml").exists()
    assert any(item.path == root / ".andycraft.toml" and item.changed for item in preview.deletes)

    uninstall_project(root, purge=False, dry_run=False)

    assert not (root / ".andycraft.toml").exists()
    assert not (root / ".andycraft" / "generated.md").exists()
    assert project_rules.read_text(encoding="utf-8") == "User-specific constraint.\n"
    assert agents.read_text(encoding="utf-8") == "User preface.\n"
    assert foreign_cursor.read_text(encoding="utf-8") == "user owned\n"
    assert not list((root / ".cursor" / "rules").glob("andycraft-*.mdc"))


def test_uninstall_purge_deletes_project_rules(tmp_path: Path) -> None:
    root = copy_fixture(tmp_path)
    init_project(root, profile="fastapi-backend", dry_run=False, ides=("cursor",))

    uninstall_project(root, purge=True, dry_run=False)

    assert not (root / ".andycraft" / "project.md").exists()


def test_reconfigure_keeps_agents_file_until_last_consumer_removed(tmp_path: Path) -> None:
    root = copy_fixture(tmp_path)
    init_project(root, profile="fastapi-backend", dry_run=False, ides=("codex", "opencode"))
    agents = root / "AGENTS.md"
    content = agents.read_bytes()
    manifest = load_manifest(root / ".andycraft.toml")
    manifest.ides = ["opencode"]
    configure_project(root, manifest, dry_run=False, replace_existing=True)
    assert agents.read_bytes() == content

    manifest.ides = ["gemini"]
    configure_project(root, manifest, dry_run=False, replace_existing=True)
    assert not agents.exists()
    assert (root / "GEMINI.md").exists()


def test_reconfigure_replaces_old_selection_and_preserves_project_rules(tmp_path: Path) -> None:
    root = copy_fixture(tmp_path)
    init_project(root, profile="fastapi-backend", dry_run=False, ides=("codex", "claude"))
    project_rules = root / ".andycraft" / "project.md"
    project_rules.write_text("Keep this project rule.\n", encoding="utf-8")
    manifest = build_manifest(
        WizardSelection(
            ides=("cursor",),
            frontend=("nextjs", "tailwind"),
        ),
        rules_version="0.3.1",
    )

    configure_project(root, manifest, dry_run=False, replace_existing=True)

    loaded = load_manifest(root / ".andycraft.toml")
    assert loaded.profile == "custom"
    assert loaded.ides == ["cursor"]
    assert loaded.backend == {}
    assert loaded.frontend == {"nextjs": True}
    assert loaded.include_modules == [
        "frontend.typescript",
        "frontend.react",
        "frontend.tailwind",
    ]
    assert project_rules.read_text(encoding="utf-8") == "Keep this project rule.\n"
    assert not (root / "AGENTS.md").exists()
    assert not (root / "CLAUDE.md").exists()
    assert (root / ".cursor" / "rules" / "andycraft-000-core.mdc").exists()
