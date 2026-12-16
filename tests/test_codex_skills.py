import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from andycraft.cli import app
from andycraft.sync import init_project, sync_project

runner = CliRunner()


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    init_project(tmp_path, profile="minimal", dry_run=False, ides=("codex",))
    (tmp_path / ".andycraft/project.md").write_text("Local requirements only.", encoding="utf-8")
    sync_project(tmp_path, dry_run=False)
    nested = tmp_path / "web"
    nested.mkdir()
    monkeypatch.chdir(nested)
    return nested


def row(path: Path, enabled: bool = True):
    return {
        "name": "sample-skill",
        "scope": "repo",
        "description": "sensitive description",
        "path": str(path / ".agents/skills/sensitive-path/SKILL.md"),
        "enabled": enabled,
    }


def snapshot(cwd: Path, skills: list):
    return {"data": [{"cwd": str(cwd), "skills": skills, "errors": []}]}


def run(file: Path, code: int, *args: str):
    result = runner.invoke(app, ["doctor", "--json", "--codex-skills", str(file), *args])
    assert result.exit_code == code, result.output
    assert "sensitive" not in result.output and str(file.parent) not in result.output
    return json.loads(result.stdout)


def test_codex_skill_collisions_are_opt_in_and_local_to_cwd(project: Path):
    skills = [row(project), row(project.parent), row(project.parent.parent, False)]
    data = snapshot(project, skills)
    data["data"].insert(0, snapshot(project.parent, skills)["data"][0])
    path = project / "snapshot.json"
    raw = json.dumps({"id": 8, "result": data}).encode()
    path.write_bytes(raw)
    assert runner.invoke(app, ["doctor", "--strict"]).exit_code == 0
    before = {p: p.read_bytes() for p in project.parent.rglob("*") if p.is_file()}
    (finding,) = run(path, 0)
    assert finding["code"] == "duplicate_codex_skill" and finding["level"] == "WARN"
    assert "1, 2" in finding["message"] and "sample-skill" in finding["message"]
    assert run(path, 1, "--strict") == [finding]
    assert before == {p: p.read_bytes() for p in project.parent.rglob("*") if p.is_file()}


def test_disabled_and_repeated_entries_do_not_create_collisions(project: Path):
    path = project / "input.json"
    same = row(project)
    for skills in (
        [],
        [same, same],
        [same, row(project.parent, False)],
        [same, dict(row(project.parent), name="other")],
    ):
        path.write_text(json.dumps(snapshot(project, skills)), encoding="utf-8")
        (finding,) = run(path, 0, "--strict")
        assert finding["code"] == "codex_skills_checked" and finding["level"] == "INFO"


def test_invalid_or_incomplete_discovery_cannot_look_clean(project: Path):
    path = project / "input.json"
    item = row(project)
    block = snapshot(project, [item])["data"][0]
    for data in (
        {},
        {"data": [block, block]},
        {"data": [dict(block, errors=["sensitive"])]},
        {"data": [dict(block, cwd=str(project.parent))]},
        {"data": [dict(block, skills=None)]},
        snapshot(project, [item, dict(item, enabled=False)]),
        snapshot(project, [item, dict(item, name="second")]),
        snapshot(project, [item, dict(item, scope="user")]),
        {"data": [block], "result": {"data": [block]}},
        {"result": {"data": [block]}, "error": {}},
        *[
            snapshot(project, [bad])
            for bad in (
                None,
                {},
                dict(item, enabled=1),
                dict(item, name="sensitive\x1b[30m"),
                dict(item, path="../sensitive"),
                dict(item, scope=None),
            )
        ],
    ):
        path.write_text(json.dumps(data), encoding="utf-8")
        (finding,) = run(path, 1)
        assert finding["code"] == "codex_skills_invalid"
    correct = json.dumps(snapshot(project, []))[:-1].encode()
    for content in (
        b"\xff",
        b"\x00",
        b"[" * 2000,
        b" " * 262145,
        correct + b',"data":[]} ',
        correct + b',"extra":NaN}',
    ):
        path.write_bytes(content)
        assert run(path, 1)[0]["code"] == "codex_skills_invalid"
    path.write_text(json.dumps(snapshot(project, [])), encoding="utf-8")
    alias = project / "alias"
    alias.hardlink_to(path)
    assert run(alias, 1)[0]["code"] == "codex_skills_invalid"
