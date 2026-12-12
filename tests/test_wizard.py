from __future__ import annotations

import io
import sys

import pytest
import typer

from andycraft import terminal
from andycraft.models import Detection, DetectionConfidence
from andycraft.wizard import (
    AREA_CHOICES,
    WizardSelection,
    _area_defaults,
    build_manifest,
    parse_multiselect,
    render_selection_summary,
    run_wizard,
)


def test_parse_multiselect_supports_defaults_all_none_and_deduplication() -> None:
    assert parse_multiselect("", 4, (0, 2)) == (0, 2)
    assert parse_multiselect("all", 3, ()) == (0, 1, 2)
    assert parse_multiselect("none", 3, (0,)) == ()
    assert parse_multiselect("3,1,3", 4, ()) == (2, 0)


def test_parse_multiselect_supports_ranges_spaces_and_russian() -> None:
    assert parse_multiselect("1,3-5", 5, ()) == (0, 2, 3, 4)
    assert parse_multiselect(" 4 2 - 4, 1 ", 5, ()) == (3, 1, 2, 0)
    assert parse_multiselect("вСе", 3, ()) == (0, 1, 2)
    assert parse_multiselect(" нет ", 3, (0,)) == ()


@pytest.mark.parametrize(
    "raw", ["4-1", "2-5", "0-2", "-1", "1-", "1--2", "1,,2", "2,", "\u0661", "²", "9" * 5000]
)
def test_parse_multiselect_rejects_malformed_ranges_and_numbers(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_multiselect(raw, 4, ())


@pytest.mark.parametrize("raw", ["x", "0", "5", "1,x"])
def test_parse_multiselect_rejects_invalid_values(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_multiselect(raw, 4, ())


def test_plain_wizard_localizes_labels_and_keeps_stable_keys(monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "stdin", io.StringIO("\n нет \n3\n2-3\n"))
    previous = terminal.tr("ru", "en")
    try:
        terminal.set_language("ru")
        manifest, selection = run_wizard(
            (Detection("python", DetectionConfidence.DETECTED),), rules_version="0.4.0"
        )
        output = capsys.readouterr()
        assert "Серверная часть [предложено]" in output.out
        assert "Выберите хотя бы один пункт." in output.err
        assert manifest.ides == ["claude", "cursor"]
        assert selection.backend == ("python",)
        assert "Агенты: Claude Code, Cursor" in render_selection_summary(selection)
        terminal.set_language("en")
        assert "Backend: Generic Python backend / API" in render_selection_summary(selection)
    finally:
        terminal.set_language(previous)


def test_keyboard_wizard_cancel_aborts_before_next_question(monkeypatch) -> None:
    def cancel(title, labels, defaults, *, require_one):
        assert labels == [item.label for item in AREA_CHOICES]
        assert defaults == (0,)
        assert not require_one
        return None

    monkeypatch.setattr(terminal, "keyboard_enabled", lambda: True)
    monkeypatch.setattr(terminal, "multiselect", cancel)
    with pytest.raises(typer.Abort):
        run_wizard((Detection("python", DetectionConfidence.DETECTED),), rules_version="0.4.0")


def test_detected_defaults_preselect_relevant_project_areas() -> None:
    detections = (
        Detection("fastapi", DetectionConfidence.DETECTED),
        Detection("gpu-cuda", DetectionConfidence.DETECTED),
        Detection("docker-compose", DetectionConfidence.DETECTED),
    )

    selected = {AREA_CHOICES[index].key for index in _area_defaults(detections)}

    assert {"backend", "ml", "infrastructure"} <= selected


def test_build_manifest_only_includes_selected_rule_families() -> None:
    selection = WizardSelection(
        ides=("cursor",),
        backend=("fastapi",),
        ml=("gpu", "llm"),
        data=("postgresql",),
        infrastructure=("docker", "compose"),
        security=("auth",),
    )

    manifest = build_manifest(selection, rules_version="0.3.1")

    assert manifest.profile == "custom"
    assert manifest.ides == ["cursor"]
    assert manifest.language == {"python": True}
    assert manifest.backend == {"fastapi": True}
    assert manifest.data == {"postgresql": True}
    assert manifest.infrastructure == {"docker": True, "compose": True}
    assert manifest.ml == {"gpu": True}
    assert "ml.llm-integrations" in manifest.include_modules
    assert "security.auth" in manifest.include_modules
    assert "frontend.react" not in manifest.include_modules
