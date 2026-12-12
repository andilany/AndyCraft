import hashlib
from pathlib import Path

import pytest

from andycraft.errors import ConfigurationError
from andycraft.facts import check_sources, discover_facts, source_marker


def test_facts_show_static_evidence_without_commands_or_config_values(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\ndependencies = ["fastapi"]\n[tool.ruff]\nname="private-value"\n'
        "[tool.pytest.ini_options]\n[tool.private-value]\n",
        encoding="utf-8",
    )
    (tmp_path / "package.json").write_text(
        '{"scripts":{"test":"private-value","lint":"private-value","build":"private-value",'
        '"private-value":"unused"}}',
        encoding="utf-8",
    )
    for folder in ("docs/adr", "tests", ".github/workflows"):
        (tmp_path / folder).mkdir(parents=True)
    findings = discover_facts(tmp_path)
    facts = {f.key: f for f in findings}
    assert list(facts) == sorted(facts)
    assert {
        "fastapi",
        "config.pytest",
        "config.ruff",
        "script.lint",
        "script.build",
    } <= facts.keys()
    assert {"directory.tests", "directory.adr", "directory.workflows"} <= facts.keys()
    assert facts["script.test"].evidence == ("package.json#scripts.test",)
    assert facts["python"].evidence == ("pyproject.toml",)
    assert facts["config.ruff"].confidence == "detected"
    assert "private-value" not in repr(findings)


def test_malformed_and_oversized_inputs_do_not_imply_configured_tools(tmp_path: Path) -> None:
    for package in ('{"scripts":42}', "[1,2]", '{"scripts":{"test":false}}', '{"bad":'):
        (tmp_path / "package.json").write_text(package, encoding="utf-8")
        (tmp_path / "pyproject.toml").write_text("[tool.ruff]\n#" + "x" * 262144, encoding="utf-8")
        assert not any(f.key.startswith(("script.", "config.")) for f in discover_facts(tmp_path))


def test_source_tracks_lf_content_and_reports_drift(tmp_path: Path) -> None:
    source = tmp_path / "docs" / "adr.md"
    source.parent.mkdir()
    source.write_bytes(b"first\r\nsecond\r\n")
    marker = source_marker(tmp_path, "docs/adr.md")
    expected = hashlib.sha256(b"first\nsecond\n").hexdigest()
    assert marker == f"<!-- andycraft:source docs/adr.md sha256={expected} -->"
    source.write_bytes(b"first\nsecond\n")
    assert check_sources(tmp_path, f"Guidance\n{marker}\n{marker}") == ()
    noncanonical = marker.replace("docs/", "docs//")
    (invalid,) = check_sources(tmp_path, f"{marker}\n{noncanonical}")
    assert invalid.code == "source_invalid"
    source.write_bytes(b"new")
    (change,) = check_sources(tmp_path, marker)
    assert (change.level, change.code) == ("WARN", "source_changed")
    newer = source_marker(tmp_path, "docs/adr.md")
    conflict = check_sources(tmp_path, f"{newer}\n{marker}")
    assert any(f.level == "ERROR" and f.code == "source_conflict" for f in conflict)
    source.unlink()
    (missing,) = check_sources(tmp_path, marker)
    assert (missing.level, missing.code) == ("WARN", "source_missing")
    with pytest.raises(ConfigurationError):
        source_marker(tmp_path, "docs/adr.md")


@pytest.mark.parametrize(
    "path",
    [
        "../README.md",
        "docs//adr.md",
        "./doc.md",
        "/doc.md",
        "C:/file.md",
        "doc.md:alt.txt",
        "con.py",
        "docs/LPT1.txt",
        "com¹.md",
        "logs./foo.md",
        "docs\\a.md",
        ".git/config",
        ".env",
        ".env.local",
        "src/secrets.json",
        "credentials.yml",
        "private.key",
        "img.png",
    ],
)
def test_disallowed_paths_are_invalid_before_lookup(tmp_path: Path, path: str) -> None:
    with pytest.raises(ConfigurationError):
        source_marker(tmp_path, path)
    (invalid,) = check_sources(tmp_path, f"<!-- andycraft:source {path} sha256={'a' * 64} -->")
    assert (invalid.level, invalid.code) == ("ERROR", "source_invalid")
    assert path not in invalid.message


def test_malformed_or_excessive_markers_fail_closed(tmp_path: Path) -> None:
    (invalid,) = check_sources(tmp_path, "<!-- andycraft:source unsafe-text -->")
    assert invalid.code == "source_invalid"
    assert "unsafe-text" not in invalid.message
    huge = f"<!-- andycraft:source README.md sha256={'a' * 64} -->\n" * 33
    assert any(f.code == "source_invalid" for f in check_sources(tmp_path, huge))


def test_linked_sources_and_directories_are_rejected(tmp_path: Path) -> None:
    folder = tmp_path / "outside"
    folder.mkdir()
    (folder / "test.md").write_bytes(b"outside")
    project = tmp_path / "project"
    project.mkdir()
    (project / "docs").symlink_to(folder, target_is_directory=True)
    (project / "linked.md").hardlink_to(folder / "test.md")
    for path in ("docs/test.md", "linked.md"):
        with pytest.raises(ConfigurationError):
            source_marker(project, path)


@pytest.mark.parametrize(
    "data", [b"a\x00b", b"\xff", b"x" * 262145], ids=["binary", "utf8", "size"]
)
def test_source_content_is_bounded_utf8_text(tmp_path: Path, data: bytes) -> None:
    (tmp_path / "input.txt").write_bytes(data)
    with pytest.raises(ConfigurationError):
        source_marker(tmp_path, "input.txt")
