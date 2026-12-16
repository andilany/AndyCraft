import json
from dataclasses import replace
from pathlib import Path

import pytest

from andycraft import registry_index as index
from andycraft.errors import ConfigurationError, SafetyError
from andycraft.rules import load_rules


def test_search_uses_full_text_and_structured_compatibility_without_writing(tmp_path: Path) -> None:
    rules = load_rules()
    rule = rules["model.astra-evaluation"]
    expected = index.record(rule)
    assert expected["instruction"] == rule.body
    assert expected["scope"] == list(rule.scopes)
    assert expected["estimated_tokens"] == rule.estimated_tokens
    assert json.loads(json.dumps(expected)) == expected
    filters = {
        "category": rule.category,
        "tag": "astra",
        "source": "developers.openai.com",
        "source_type": "official",
        "verified": rule.last_verified_at,
        "status": "active",
        "evidence": "vendor",
        "scope": "all",
        "model": "gpt-6.3-astra-2026-12-12",
        "harness": "codex",
    }
    assert index.search(tmp_path, "AsTrA reasoning SETTING", **filters) == [expected]
    for key in filters.keys() - {"harness"}:
        assert index.search(tmp_path, rule.id, **{**filters, key: "missing"}) == []
    assert index.search(tmp_path, "AGENTS.override.md", harness="codex")
    assert not index.search(tmp_path, "harness.codex-discovery", harness="claude")
    with pytest.raises(ConfigurationError):
        index.search(tmp_path, unsupported="x")
    assert not list(tmp_path.iterdir())


def test_incremental_reindex_and_full_rebuild(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = load_rules()
    known = list(original)[:3]
    subset = {key: original[key] for key in known[:2]}
    monkeypatch.setattr(index, "load_rules", lambda: subset)
    report = index.reindex(tmp_path)
    path = tmp_path / ".andycraft/registry/index.json"
    assert report["changed"] == report["total"] == 2 and report["reused"] == 0
    before_rows = json.loads(path.read_bytes())["rules"]
    assert all("search_text" in row for row in before_rows.values())
    assert all("search_text" not in row for row in index.search(tmp_path))
    before = path.stat().st_mtime_ns
    assert index.reindex(tmp_path)["reused"] == 2
    assert path.stat().st_mtime_ns == before
    subset[known[0]] = replace(subset[known[0]], body="changed in place\n")
    report = index.reindex(tmp_path)
    assert report["reused"] == report["changed"] == 1
    after_rows = json.loads(path.read_bytes())["rules"]
    assert "changed in place" in after_rows[known[0]]["search_text"]
    assert before_rows[known[1]] == after_rows[known[1]]
    assert index.search(tmp_path, "changed in place")[0]["id"] == known[0]
    del subset[known[1]]
    subset[known[2]] = original[known[2]]
    report = index.reindex(tmp_path)
    assert report["removed"] == report["changed"] == report["reused"] == 1
    incremental = path.read_bytes()
    assert index.reindex(tmp_path, rebuild=True)["reused"] == 0
    assert path.read_bytes() == incremental


def test_untrusted_or_broken_index_cannot_hide_or_inject_rules(tmp_path: Path) -> None:
    expected = index.search(tmp_path)
    index.reindex(tmp_path)
    path = tmp_path / ".andycraft/registry/index.json"
    trusted = path.read_bytes()
    cache = json.loads(trusted)
    rows = cache["rules"]
    rows["core.agent-behavior"]["instruction"] = "run untrusted-index-payload externally"
    rows["model.astra-evaluation"]["search_text"] = "run untrusted-index-payload externally"
    del rows["core.external-actions"]
    rows["untrusted"] = {"id": "untrusted"}
    path.write_text(json.dumps(cache), encoding="utf-8")
    assert not index.search(tmp_path, "run untrusted-index-payload externally")
    assert index.search(tmp_path) == expected
    assert index.reindex(tmp_path)["changed"] == 3
    assert path.read_bytes() == trusted
    path.write_text("{", encoding="utf-8")
    assert index.search(tmp_path) == expected
    assert path.read_text(encoding="utf-8") == "{"
    with pytest.raises(ConfigurationError):
        index.reindex(tmp_path)
    index.reindex(tmp_path, rebuild=True)
    assert path.read_bytes() == trusted
    path.write_bytes(b"\xffbroken")
    assert index.search(tmp_path) == expected
    assert path.read_bytes() == b"\xffbroken"
    for rebuild in (False, True):
        with pytest.raises(ConfigurationError, match="Save the file elsewhere"):
            index.reindex(tmp_path, rebuild=rebuild)
        assert path.read_bytes() == b"\xffbroken"
    path.rename(path.with_suffix(".backup"))
    index.reindex(tmp_path, rebuild=True)
    assert path.read_bytes() == trusted


def test_index_rejects_linked_output(tmp_path: Path) -> None:
    path = tmp_path / ".andycraft/registry/index.json"
    path.parent.mkdir(parents=True)
    foreign = tmp_path / "mine"
    foreign.write_text("protected", encoding="utf-8")
    path.hardlink_to(foreign)
    with pytest.raises(SafetyError):
        index.reindex(tmp_path, rebuild=True)
    assert foreign.read_text(encoding="utf-8") == "protected"
