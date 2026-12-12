from pathlib import Path

import pytest

from andycraft.errors import ConfigurationError
from andycraft.project import ProjectPaths, find_project_root


def test_find_project_root_uses_nearest_git_ancestor(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    nested = repo / "a" / "b"
    nested.mkdir(parents=True)
    (repo / ".git").mkdir()
    assert find_project_root(nested) == repo.resolve()


@pytest.mark.parametrize("manifest", [".andycraft.toml", ".ai-rules.toml"])
def test_nested_project_manifest_wins_within_git_boundary(tmp_path: Path, manifest: str) -> None:
    (tmp_path / ".git").mkdir()
    project = tmp_path / "service"
    nested = project / "src"
    nested.mkdir(parents=True)
    (project / manifest).touch()
    assert find_project_root(nested) == project.resolve()
    (nested / ".git").touch()
    assert find_project_root(nested) == nested.resolve()


def test_project_paths_are_fixed(tmp_path: Path) -> None:
    paths = ProjectPaths(tmp_path)
    assert paths.manifest == tmp_path / ".andycraft.toml"
    assert paths.generated == tmp_path / ".andycraft" / "generated.md"
    assert paths.cursor_rules_dir == tmp_path / ".cursor" / "rules"
    assert paths.legacy_cursor_rule == tmp_path / ".cursor" / "rules" / "engineering.mdc"


def test_project_with_both_manifests_is_ambiguous(tmp_path: Path) -> None:
    (tmp_path / ".ai-rules.toml").touch()
    (tmp_path / ".andycraft.toml").touch()
    with pytest.raises(ConfigurationError, match="both"):
        ProjectPaths(tmp_path)
