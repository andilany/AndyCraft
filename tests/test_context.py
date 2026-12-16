import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from andycraft import menus
from andycraft.cli import app
from andycraft.manifest import load_manifest
from andycraft.project import ProjectPaths
from andycraft.sync import sync_project

runner = CliRunner()


def run(*args: str, code: int = 0) -> str:
    result = runner.invoke(app, args)
    assert result.exit_code == code, (result.output, result.exception)
    return result.stdout


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> ProjectPaths:
    monkeypatch.chdir(tmp_path)
    run("init", "--profile", "fastapi-backend")
    return ProjectPaths(tmp_path)


def test_cli_default_is_compact_and_specialists_are_retrievable(project: ProjectPaths) -> None:
    assert load_manifest(project.manifest).context_mode == "compact"
    compact = project.generated.read_text(encoding="utf-8")
    assert "andycraft context" in compact
    assert "core.external-actions" in compact
    assert "quality.anti-cheating" in compact
    assert "security.secrets" in compact
    assert "backend.fastapi" not in compact
    for directory in (
        project.cursor_rules_dir,
        project.claude_native_dir,
        project.copilot_native_dir,
    ):
        text = "".join(p.read_text(encoding="utf-8") for p in directory.iterdir())
        assert "andycraft context" in text
        assert "backend.fastapi" not in text
    assert "backend.fastapi" in run("context")
    single = run("context", "backend.fastapi")
    assert "# FastAPI" in single and "profile:fastapi-backend" in single
    assert "messaging.rabbitmq" not in single
    run("context", "ml.gpu-cuda", code=1)
    run("sync", "--check")
    report = json.loads(run("explain", "--json"))
    assert report["mode"] == "compact"
    assert report["agents"]["codex"]["bytes"] == len(project.codex.read_bytes())
    assert "andycraft context" in project.codex.read_text(encoding="utf-8")
    assert "backend.fastapi" not in project.codex.read_text(encoding="utf-8")
    assert report["agents"]["cursor"]["bytes"] == sum(
        len(p.read_bytes()) for p in project.cursor_rules_dir.glob("*.mdc")
    )
    assert report["agents"]["copilot"]["bytes"] == len(project.copilot.read_bytes()) + sum(
        len(p.read_bytes()) for p in project.copilot_native_dir.glob("*.instructions.md")
    )
    rules = {rule["id"]: rule for rule in report["rules"]}
    assert rules["backend.fastapi"]["delivery"] == "on_demand"
    assert rules["core.agent-behavior"]["delivery"] == "persistent"
    assert rules["backend.fastapi"]["path"] == "rules/backend/fastapi.md"
    assert report["agents"]["codex"]["estimated_tokens"] > 0
    assert "backend.fastapi" in run("explain")


def test_explain_compares_persistent_bullets_only_on_request(
    project: ProjectPaths, tmp_path_factory: pytest.TempPathFactory
) -> None:
    reference = tmp_path_factory.mktemp("shared") / "personal.md"
    line = "- Report skipped or unavailable verification explicitly."
    fastapi = run("context", "backend.fastapi")
    specialist = next(s for s in fastapi.splitlines() if s.startswith("- "))
    raw = f"# Private note\r\n{line}\r\n{line}\r\n{specialist}\r\n".encode()
    reference.write_bytes(raw)
    original = json.loads(run("explain", "--json"))
    assert "instruction_overlap" not in original
    before = project.codex.read_bytes()
    result = run("explain", "--compare-instructions", str(reference), "--json")
    assert "Private note" not in result and str(reference) not in result
    report = json.loads(result)
    overlap = report.pop("instruction_overlap")
    total = overlap.pop("total_bullets")
    assert total > 1
    assert overlap == {
        "matched_bullets": 1,
        "matched_bytes": len(line.encode()),
        "rules": {"core.verification": 1},
    }
    assert report == original
    text = run("explain", "--compare-instructions", str(reference))
    assert "core.verification" in text and f"1 of {total}" in text
    assert "Private note" not in text and line not in text
    assert project.codex.read_bytes() == before and reference.read_bytes() == raw
    reference.write_text(line.replace("Report", "Never report"), encoding="utf-8")
    result = run("explain", "--compare-instructions", str(reference), "--json")
    assert json.loads(result)["instruction_overlap"]["matched_bytes"] == 0
    reference.write_bytes(project.generated.read_bytes())
    result = run("explain", "--compare-instructions", str(reference), "--json")
    assert json.loads(result)["instruction_overlap"]["matched_bullets"] == total


@pytest.mark.parametrize("data", [b"private\x00", b"private" * 40000, b"private\xff"])
def test_explain_rejects_bad_reference_without_echoing_it(project: ProjectPaths, data: bytes):
    ref = project.root / "private.md"
    ref.write_bytes(data)
    result = run("explain", "--compare-instructions", ref.name, "--json", code=1)
    assert "error" in json.loads(result) and "private" not in result


def test_explain_rejects_linked_reference(project: ProjectPaths) -> None:
    alias = project.root / "copy.md"
    alias.hardlink_to(project.codex)
    result = run("explain", "--compare-instructions", alias.name, "--json", code=1)
    assert "error" in json.loads(result)


def test_full_mode_and_pin_preserve_project_text(project: ProjectPaths) -> None:
    project.project_rules.write_text("Only approved invoices can be paid.\n", encoding="utf-8")
    original = project.manifest.read_text(encoding="utf-8")
    project.manifest.write_text(
        'always_modules = ["backend.fastapi"] # reviewed\n' + original, encoding="utf-8"
    )
    run("sync")
    run("doctor", "--strict")
    assert "approved invoices" in project.codex.read_text(encoding="utf-8")
    assert "backend.fastapi" in project.generated.read_text(encoding="utf-8")
    assert "# reviewed" in project.manifest.read_text(encoding="utf-8")
    size = project.generated.stat().st_size
    project.manifest.write_text(original.replace('"compact"', '"full"'), encoding="utf-8")
    run("sync", "--check", code=1)
    run("sync")
    assert project.generated.stat().st_size > size
    assert "messaging.rabbitmq" in project.generated.read_text(encoding="utf-8")
    assert "andycraft context" not in project.generated.read_text(encoding="utf-8")
    assert "approved invoices" in project.copilot.read_text(encoding="utf-8")
    project.manifest.write_text(original, encoding="utf-8")
    run("sync")
    assert not list(project.claude_native_dir.glob("300-*"))
    assert not list(project.cursor_rules_dir.glob("*-300-*"))
    run("sync", "--check")
    run("doctor", "--strict")


@pytest.mark.parametrize("filename", [".andycraft.toml", ".ai-rules.toml"])
def test_mode_absent_stays_full(filename: str, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    path = tmp_path / filename
    path.write_text('profile = "fastapi-backend"\n# keep\n', encoding="utf-8")
    run("sync")
    assert "context_mode" not in path.read_text(encoding="utf-8")
    assert "# keep" in path.read_text(encoding="utf-8")
    assert "backend.fastapi" in ProjectPaths(tmp_path).generated.read_text(encoding="utf-8")
    assert json.loads(run("explain", "--json"))["mode"] == "full"
    run("sync", "--check")


def test_budget_is_per_agent_utf8_and_reconfigure_keeps_it(project: ProjectPaths) -> None:
    project.project_rules.write_text("Проверка\n", encoding="utf-8")
    limit = json.loads(run("explain", "--json"))["agents"]["codex"]["bytes"]
    content = project.manifest.read_text(encoding="utf-8")
    project.manifest.write_text(f"max_context_bytes = {limit}\n" + content, encoding="utf-8")
    run("reconfigure", "--yes", "--profile", "fastapi-backend", "--ide", "codex")
    run("doctor", "--strict")
    project.project_rules.write_text("Проверка!\n", encoding="utf-8")
    run("sync", "--check", code=1)
    run("sync")
    findings = json.loads(run("doctor", "--strict", "--json", code=1))
    assert [f["code"] for f in findings] == ["context_over_budget"]
    assert "codex" in findings[0]["message"]
    assert not sync_project(project.root, dry_run=True).changed


@pytest.mark.parametrize(
    "line",
    [
        'context_mode = "auto"',
        "max_context_bytes = true",
        "max_context_bytes = -5",
        'always_modules = ["missing.module"]',
        'always_modules = ["backend.fastapi"]\nexclude_modules = ["backend.fastapi"]',
    ],
)
def test_invalid_context_fails_before_writes(line: str, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    manifest = tmp_path / ".andycraft.toml"
    manifest.write_text(line, encoding="utf-8")
    run("sync", code=1)
    assert list(tmp_path.iterdir()) == [manifest]
    assert manifest.read_text(encoding="utf-8") == line


def test_project_exclusions_are_respected_and_conflicts_are_visible(project: ProjectPaths) -> None:
    project.manifest.write_text(
        'exclude_modules = ["backend.fastapi"]\ninclude_modules = ["backend.fastapi"]\n'
        + project.manifest.read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    run("sync")
    run("context", "backend.fastapi", code=1)
    project.project_rules.write_text("Approved.\n", encoding="utf-8")
    (project.root / "AGENTS.override.md").write_text("Local.\n", encoding="utf-8")
    codes = {f["code"] for f in json.loads(run("doctor", "--json"))}
    assert {"module_conflict", "codex_adapter_shadowed"} <= codes


def test_menu_does_not_offer_unsynced_modules(
    project: ProjectPaths, monkeypatch: pytest.MonkeyPatch
) -> None:
    project.manifest.write_text(
        'include_modules = ["frontend.accessibility"]\n' + project.manifest.read_text("utf-8"),
        encoding="utf-8",
    )
    shown = {}

    def capture(title, actions, *, details):
        shown.update(details)
        return "q"

    monkeypatch.setattr(menus, "select", capture)
    assert menus.choose_context(project) == "q"
    assert "frontend.accessibility" not in run("context")
    run("context", "frontend.accessibility", code=1)
    assert "frontend.accessibility" not in shown
    assert "backend.fastapi" in shown
    run("sync")
    menus.choose_context(project)
    assert "frontend.accessibility" in shown
    assert "frontend.accessibility" in run("context", "frontend.accessibility")


def test_context_list_excludes_drifted_content_until_sync(project: ProjectPaths) -> None:
    run("rules", "enable", "behavior.progress-updates")
    assert "behavior.progress-updates" in run("context")
    project.manifest.write_text(
        "progress_seconds = 125\n" + project.manifest.read_text("utf-8"), encoding="utf-8"
    )
    before = project.lock.read_bytes()
    rejected = runner.invoke(app, ["context", "behavior.progress-updates"])
    assert rejected.exit_code == 1 and "diff" in rejected.output
    listing = run("context")
    assert "behavior.progress-updates" not in listing
    assert "backend.fastapi" in listing
    assert project.lock.read_bytes() == before
    run("sync")
    assert "behavior.progress-updates" in run("context")
    assert "125 seconds" in run("context", "behavior.progress-updates")


def test_explicit_full_mode_and_shared_ide_budget(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    run(
        "init",
        "--profile",
        "fastapi-backend",
        "--ide",
        "codex",
        "--ide",
        "opencode",
        "--context",
        "full",
    )
    report = json.loads(run("explain", "--json"))
    assert report["mode"] == "full"
    assert report["agents"]["codex"] == report["agents"]["opencode"]
    paths = ProjectPaths(tmp_path)
    assert report["agents"]["codex"]["bytes"] == sum(
        len(p.read_bytes()) for p in (paths.codex, paths.generated, paths.project_rules)
    )
    assert all(r["delivery"] == "persistent" for r in report["rules"])
    assert "backend.fastapi" in ProjectPaths(tmp_path).generated.read_text(encoding="utf-8")


def test_source_drift_detected_without_importing_untrusted_text(project: ProjectPaths) -> None:
    source = project.root / "package.json"
    source.write_text('{"scripts":{"test":"DO_NOT_EXECUTE"}}', encoding="utf-8")
    raw = run("facts", "--json")
    assert "DO_NOT_EXECUTE" not in raw
    assert "script.test" in {fact["key"] for fact in json.loads(raw)}
    assert "script.test" in run("facts")
    marker = run("facts", "--source", "package.json")
    assert marker.startswith("<!-- andycraft:source package.json sha256=")
    project.project_rules.write_text("Run the test script.\n" + marker, encoding="utf-8")
    run("sync")
    run("doctor", "--strict")
    assert "DO_NOT_EXECUTE" not in project.codex.read_text(encoding="utf-8")
    source.write_text("{}", encoding="utf-8")
    before = project.project_rules.read_bytes()
    run("sync", "--check")
    assert "source_changed" in run("doctor", "--strict", "--json", code=1)
    assert project.project_rules.read_bytes() == before
    run("facts", "--source", "../outside.md", code=1)


@pytest.mark.parametrize("filename", ["AGENTS.md", ".github/copilot-instructions.md"])
def test_cannot_pin_the_file_containing_its_own_hash(project: ProjectPaths, filename: str) -> None:
    run("facts", "--source", filename, code=1)


def test_stale_outputs_of_deselected_agents_are_reported_but_not_removed(
    project: ProjectPaths,
) -> None:
    old = project.codex.read_bytes()
    project.manifest.write_text('profile = "custom"\nides = ["copilot"]\n', encoding="utf-8")
    project.project_rules.write_text("New instructions.\n", encoding="utf-8")
    run("sync")
    run("sync", "--check")
    findings = json.loads(run("doctor", "--json", "--strict", code=1))
    warnings = [f["message"] for f in findings if f["code"] == "unselected_adapter"]
    assert any("AGENTS.md" in message for message in warnings)
    assert any("cursor" in message for message in warnings)
    assert project.codex.read_bytes() == old
    run("reconfigure", "--yes", "--profile", "custom", "--ide", "copilot")
    run("doctor", "--strict")
    assert not project.codex.exists()


def test_hardlinked_project_text_is_not_redistributed(project: ProjectPaths) -> None:
    before = project.codex.read_bytes()
    other = project.root / "other.md"
    other.write_text("Private notes\n", encoding="utf-8")
    project.project_rules.unlink()
    project.project_rules.hardlink_to(other)
    run("sync", code=1)
    assert project.codex.read_bytes() == before
    assert "Private notes" not in run("doctor", "--json", code=1)


@pytest.mark.parametrize("key", ["max_context_bytes", "context_mode", "always_modules"])
def test_misplaced_context_policy_must_not_silently_disappear(
    tmp_path: Path, monkeypatch, key: str
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".andycraft.toml").write_text(f"[backend]\n{key} = 42\n", encoding="utf-8")
    assert key in run("doctor", "--strict", "--json", code=1)
    run("sync", code=1)
    assert not (tmp_path / ".andycraft").exists()


def test_orphan_snapshot_is_not_overwritten_or_deleted(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    paths = ProjectPaths(tmp_path)
    paths.rules_dir.mkdir()
    paths.generated.write_text("Personal notes\n", encoding="utf-8")
    run("init", "--profile", "custom", code=1)
    run("uninstall", "--yes")
    assert paths.generated.read_text(encoding="utf-8") == "Personal notes\n"
    assert not paths.manifest.exists()
