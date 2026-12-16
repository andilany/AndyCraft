from pathlib import Path

import pytest

from andycraft.adapters.native import group_effective_rules
from andycraft.adapters.outputs import measure_context, render_adapters
from andycraft.doctor import doctor_project
from andycraft.errors import ConfigurationError
from andycraft.ides import normalize_ides
from andycraft.lifecycle import uninstall_project
from andycraft.managed_blocks import OWNER
from andycraft.models import ContextMode, EffectiveRules, RuleDocument, RuleSeverity
from andycraft.project import ProjectPaths
from andycraft.rendering import render_generated_rules
from andycraft.sync import sync_project


def rule(name: str, title: str = "Example") -> RuleDocument:
    return RuleDocument(name, title, RuleSeverity.PREFERRED, (), "", f"# {title}\nUse {name}.")


def test_extended_registry_categories_are_never_lost_in_native_outputs() -> None:
    prefixes = ("behavior", "execution", "context", "model", "harness", "documentation", "future")
    rules = tuple(rule(f"{prefix}.example") for prefix in prefixes)
    groups = group_effective_rules(EffectiveRules((), rules, {}))
    assert sorted(item.id for group in groups for item in group.rules) == sorted(
        item.id for item in rules
    )


def test_shared_compact_delivery_and_antigravity_snapshot(tmp_path: Path) -> None:
    paths = ProjectPaths(tmp_path)
    agents = normalize_ides(
        ("codex", "claude", "cursor", "zed", "antigravity", "gemini", "copilot"),
        default_all=False,
    )
    core = rule("core.example")
    optional = rule("backend.example", 'API: "v2"')
    effective = EffectiveRules(
        (core.id,), (core,), {core.id: "core:required", optional.id: "profile:test"}, (optional,)
    )
    project = "Keep invoice IDs stable.\n"
    generated = render_generated_rules(effective, "1")
    outputs = render_adapters(paths, effective, project, agents, ContextMode.COMPACT, generated)
    entries = dict(output.entry for output in outputs if output.entry)
    native = {output.native.directory: output.native.files for output in outputs if output.native}
    assert sum(out.entry[0] == paths.codex for out in outputs if out.entry) == 1
    assert entries[paths.codex].count(core.body) == 1
    assert entries[paths.zed].count(project) == 1
    assert "@./AGENTS.md" in entries[paths.gemini]
    assert "@AGENTS.md" in entries[paths.claude]
    assert project not in entries[paths.copilot]
    for folder in (paths.copilot_native_dir, paths.cursor_rules_dir, paths.claude_native_dir):
        body = "".join(native[folder].values())
        assert "AGENTS.md" in body
        assert core.body not in body and project not in body
    assert native[paths.antigravity_native_dir] == {
        "andycraft-backend.example.md": (
            '---\ntrigger: model_decision\ndescription: "API: \\"v2\\""\n---\n\n'
            f"{OWNER}\n\n<!-- source: profile:test; rule: backend.example -->\n"
            '# API: "v2"\nUse backend.example.\n'
        )
    }
    sizes = measure_context(paths, outputs, generated, project)
    assert sizes["antigravity"].bytes > sizes["codex"].bytes
    assert "AGENTS.md" in sizes["antigravity"].files
    assert "AGENTS.md" in sizes["gemini"].files
    assert "AGENTS.md" in sizes["claude"].files
    assert ".rules" in sizes["zed"].files
    assert set(sizes) == set(agents)
    for ide, names in (
        ("cursor", ("AGENTS.md",)),
        ("copilot", ("AGENTS.md", "CLAUDE.md", "GEMINI.md")),
    ):
        shared = {name: len(entries[tmp_path / name].encode()) for name in names}
        assert sizes[ide].shared_files == shared
        assert sizes[ide].total_bytes == sizes[ide].bytes + sum(shared.values())
        assert sizes[ide].total_estimated_tokens == (sizes[ide].total_bytes + 3) // 4


def test_zed_prefers_existing_rules_and_cleanup_keeps_user_text(tmp_path: Path) -> None:
    paths = ProjectPaths(tmp_path)
    paths.zed.write_text("Personal conventions\n", encoding="utf-8")
    paths.manifest.write_text(
        'profile = "fastapi-backend"\nides = ["zed", "antigravity"]\ncontext_mode = "compact"\n',
        encoding="utf-8",
    )
    sync_project(tmp_path, dry_run=False)
    assert paths.zed.read_text(encoding="utf-8").startswith("Personal conventions\n")
    assert "core.agent-behavior" in paths.zed.read_text(encoding="utf-8")
    assert (paths.antigravity_native_dir / "andycraft-backend.fastapi.md").exists()
    foreign = paths.antigravity_native_dir / "team.md"
    foreign.write_text("Team rules\n", encoding="utf-8")
    assert not sync_project(tmp_path, dry_run=True).changed
    assert not any("adapter_" in item.code for item in doctor_project(tmp_path))
    uninstall_project(tmp_path, dry_run=False, purge=False)
    assert paths.zed.read_text(encoding="utf-8") == "Personal conventions\n"
    assert list(paths.antigravity_native_dir.iterdir()) == [foreign]


def test_zed_uses_shared_file_unless_shadowed(tmp_path: Path) -> None:
    paths = ProjectPaths(tmp_path)
    paths.manifest.write_text(
        'profile = "custom"\nides = ["zed", "codex"]\ncontext_mode = "compact"\n',
        encoding="utf-8",
    )
    result = sync_project(tmp_path, dry_run=False)
    assert sum(item.path == paths.codex for item in result.writes) == 1
    assert not paths.zed.exists()
    (tmp_path / ".cursorrules").write_text("Personal conventions\n", encoding="utf-8")
    with pytest.raises(ConfigurationError, match=r"\.cursorrules"):
        sync_project(tmp_path, dry_run=False)
    assert not paths.zed.exists()


def test_antigravity_rejects_untrusted_file_names(tmp_path: Path) -> None:
    effective = EffectiveRules((), (), {}, (rule("../escape"),))
    with pytest.raises(ConfigurationError, match="identifier"):
        render_adapters(
            ProjectPaths(tmp_path), effective, "", ("antigravity",), ContextMode.COMPACT, ""
        )


def test_doctor_checks_vendor_limits_in_utf8(tmp_path: Path) -> None:
    paths = ProjectPaths(tmp_path)
    paths.codex.write_text("ю" * 17000, encoding="utf-8")
    paths.manifest.write_text(
        'profile = "custom"\nides = ["codex", "antigravity"]\n',
        encoding="utf-8",
    )
    sync_project(tmp_path, dry_run=False)
    codes = {item.code for item in doctor_project(tmp_path)}
    assert {"codex_adapter_size", "antigravity_adapter_size"} <= codes


def test_root_entry_newlines_survive_sync_diagnostics_and_cleanup(tmp_path: Path) -> None:
    paths = ProjectPaths(tmp_path)
    files = (paths.codex, paths.zed, paths.claude, paths.gemini, paths.copilot)
    paths.copilot.parent.mkdir()
    before = b"Team context\r\nKeep this.\r\n"
    for file in files:
        file.write_bytes(before)
    paths.manifest.write_text(
        'profile = "custom"\nides = ["codex", "zed", "claude", "gemini", "copilot"]\n'
        'context_mode = "compact"\n',
        encoding="utf-8",
    )
    sync_project(tmp_path, dry_run=False)
    for file in files:
        assert file.read_bytes().startswith(before)
    assert not sync_project(tmp_path, dry_run=True).changed
    assert not any("adapter_" in item.code for item in doctor_project(tmp_path))
    uninstall_project(tmp_path, dry_run=False, purge=False)
    for file in files:
        assert file.read_bytes() == before


def test_foreign_rules_directory_survives_cleanup(tmp_path: Path) -> None:
    paths = ProjectPaths(tmp_path)
    paths.zed.mkdir()
    foreign = paths.zed / "other.md"
    foreign.write_text("Personal conventions\n", encoding="utf-8")
    paths.manifest.write_text('profile = "custom"\nides = ["codex"]\n', encoding="utf-8")
    sync_project(tmp_path, dry_run=False)
    uninstall_project(tmp_path, dry_run=False, purge=False)
    assert foreign.read_text(encoding="utf-8") == "Personal conventions\n"


def test_existing_shared_imports_are_not_duplicated(tmp_path: Path) -> None:
    paths = ProjectPaths(tmp_path)
    paths.manifest.write_text(
        'profile = "custom"\nides = ["codex", "claude", "gemini"]\ncontext_mode = "compact"\n',
        encoding="utf-8",
    )
    for path in (paths.claude, paths.gemini):
        path.write_text("@./AGENTS.md\nKeep this.\n", encoding="utf-8")
    sync_project(tmp_path, dry_run=False)
    assert not sync_project(tmp_path, dry_run=True).changed
    for path in (paths.claude, paths.gemini):
        content = path.read_text(encoding="utf-8")
        assert content.count("AGENTS.md") == 1
        assert ".andycraft/" not in content
        assert content.startswith("@./AGENTS.md\nKeep this.")


@pytest.mark.parametrize("fence", ["```", "~~~"])
def test_documented_import_inside_code_is_not_active(fence: str) -> None:
    from andycraft.adapters.gemini import render_gemini

    sample = f"{fence}markdown\n@AGENTS.md\n{fence}\n"
    content = render_gemini(sample, shared=True)
    assert content.startswith(sample)
    assert "@./AGENTS.md" in content


def test_cli_and_wizard_offer_zed_antigravity_and_cline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from typer.testing import CliRunner

    from andycraft.bootstrap import BOOTSTRAP_IDES
    from andycraft.cli import app
    from andycraft.manifest import load_manifest
    from andycraft.wizard import IDE_CHOICES

    agents = ("zed", "antigravity", "cline")
    assert set(agents) <= {option.key for option in IDE_CHOICES}
    assert set(agents).isdisjoint(BOOTSTRAP_IDES)
    monkeypatch.chdir(tmp_path)
    paths = ProjectPaths(tmp_path)
    cline_rules = tmp_path / ".clinerules"
    cline_rules.mkdir()
    custom = cline_rules / "team.md"
    custom.write_text("Personal conventions\n", encoding="utf-8")
    args = [arg for ide in agents for arg in ("--ide", ide)]
    result = CliRunner().invoke(app, ["init", "--profile", "custom", *args])
    assert result.exit_code == 0, (result.output, result.exception)
    assert load_manifest(paths.manifest).ides == list(agents)
    assert paths.codex.read_text(encoding="utf-8").count("<!-- andycraft:start -->") == 1
    assert custom.read_text(encoding="utf-8") == "Personal conventions\n"
    assert not sync_project(tmp_path, dry_run=True).changed
