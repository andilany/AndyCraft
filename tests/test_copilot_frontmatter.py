from pathlib import Path

import pytest

from andycraft.errors import ConfigurationError

from andycraft.managed_blocks import OWNER
from andycraft.sync import init_project, sync_project


def test_copilot_sync_moves_ownership_marker_below_apply_to(tmp_path: Path) -> None:
    init_project(tmp_path, profile="fastapi-backend", dry_run=False, ides=("copilot",))
    directory = tmp_path / ".github/instructions/andycraft"
    core = directory / "000-core.instructions.md"
    frontmatter = '---\napplyTo: "**"\n---\n\n'
    old = f"{OWNER}\n{frontmatter}Previous content\n"
    core.write_text(old, encoding="utf-8")

    assert sync_project(tmp_path, dry_run=True).changed
    assert core.read_text(encoding="utf-8") == old
    with pytest.raises(ConfigurationError, match="Local"):
        sync_project(tmp_path, dry_run=False)
    assert core.read_text(encoding="utf-8") == old
    # Projects created before the lock was introduced can migrate the legacy marker.
    (tmp_path / ".andycraft/rules.lock.json").unlink()
    assert sync_project(tmp_path, dry_run=False).changed
    assert core.is_file()
    for path in directory.glob("*.instructions.md"):
        content = path.read_text(encoding="utf-8")
        assert content.startswith(f"{frontmatter}{OWNER}\n")
        assert content.count(OWNER) == 1
    assert not sync_project(tmp_path, dry_run=True).changed
