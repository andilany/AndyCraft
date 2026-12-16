import json
from pathlib import Path
from unittest.mock import Mock

import pytest
from typer.testing import CliRunner

from andycraft import registry_sources
from andycraft.cli import app
from andycraft.registry_sources import catalog_digest
from andycraft.rules import load_rules

runner = CliRunner()


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)


def invoke(*args: str, code: int = 0):
    result = runner.invoke(app, [*args, "--json"])
    assert result.exit_code == code, (result.exception, result.stdout)
    return json.loads(result.stdout)


def test_validate_pinned_catalog_offline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    transport = Mock(side_effect=AssertionError("Validation must remain offline"))
    monkeypatch.setattr(registry_sources, "HTTPSConnection", transport)
    digest = catalog_digest()
    assert invoke("registry", "validate")["external_sha256_verified"] is False
    for supplied in (digest, digest.upper()):
        report = invoke("registry", "validate", "--expected-sha256", supplied)
        assert report["valid"] and report["sha256"] == digest
        assert report["external_sha256_verified"] is True
    assert report["history"] and report["profiles"] and report["rules"] == len(load_rules())
    assert isinstance(report["issues"], list)
    error = invoke("registry", "validate", "--expected-sha256", "0" * 64, code=1)
    assert "external SHA-256" in error["error"]
    transport.assert_not_called()
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("value", ["", "broken-input", "g" * 64, "0" * 63, "0" * 65])
def test_reject_invalid_external_digest_without_echoing_input(value: str) -> None:
    report = invoke("registry", "validate", "--expected-sha256", value, code=1)
    assert "64 hexadecimal" in report["error"]
    if value:
        assert value not in report["error"]


def test_search_list_and_versioned_info(tmp_path: Path) -> None:
    records = invoke("rules", "list")
    assert len(records) == len(load_rules())
    assert all("search_text" not in entry for entry in records)
    matches = invoke(
        "rules",
        "search",
        "Astra",
        "--model",
        "gpt-6.3-astra",
        "--tag",
        "astra",
        "--source-type",
        "official",
        "--category",
        "model-adaptation",
    )
    assert matches == [invoke("rules", "info", "model.astra-evaluation")]
    history = invoke("rules", "info", "quality.ruff", "--version", "1.0.0")
    assert history["version"] == "1.0.0" and history["path"].startswith("rules/history/")
    assert invoke("rules", "info", "unknown", code=1)["error"]
    assert invoke("rules", "info", "quality.ruff", "--version", "0.0.0", code=1)["error"]
    assert not list(tmp_path.iterdir())
    assert invoke("registry", "reindex")["changed"] == len(records)
    assert invoke("registry", "reindex")["changed"] == 0
    assert invoke("registry", "reindex", "--rebuild")["changed"] == len(records)


def test_human_readable_output() -> None:
    for args, content in (
        (["rules", "list"], "quality.ruff"),
        (["rules", "search", "Astra"], "model.astra-evaluation"),
        (["rules", "info", "behavior.independent-judgment"], "https://"),
        (["registry", "validate"], catalog_digest()),
        (["registry", "reindex"], "index.json"),
    ):
        result = runner.invoke(app, args)
        assert result.exit_code == 0, (result.exception, result.stdout)
        assert content in result.stdout


def test_refresh_dry_run_and_offline_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    transport = Mock(side_effect=TimeoutError)
    monkeypatch.setattr(registry_sources, "HTTPSConnection", transport)
    report = invoke("registry", "refresh", "--dry-run")
    assert report["unavailable"] and not report["affected_rules"]
    assert not list(tmp_path.iterdir())
