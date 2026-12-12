import runpy
from pathlib import Path

import pytest

pilot = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "evaluate.py"))


def results():
    rows = pilot["empty_results"]()
    for row in rows.values():
        row.update(dict.fromkeys(pilot["SETTINGS"], "fixed"))
        row.update(dict.fromkeys(pilot["CHECKS"], True))
        row.update(dict.fromkeys(pilot["COUNTS"], 0))
        row.update(seconds=10, cost_usd=None)
    return rows


def test_pilot_counts_all_variants_and_keeps_failures_visible():
    rows = results()
    assert set(rows) == {f"{task}/{arm}" for task in ("cursor", "doctor") for arm in "ABCD"}
    rows["cursor/B"].update(independent_tests=False, seconds=100)
    rows["doctor/D"].update(business=False, interventions=1, output_tokens=None)
    report = pilot["summarize"](rows)
    assert report["A"]["successes"] == 2
    assert report["B"]["successes"] == report["D"]["successes"] == 1
    assert report["B"]["seconds"] == 55
    assert report["D"]["interventions"] == 0.5
    assert report["D"]["output_tokens"] is None
    assert report["C"]["cost_usd"] is None


@pytest.mark.parametrize(
    "change",
    [
        {"model": "other"},
        {"reasoning": ""},
        {"independent_tests": None},
        {"business": 1},
        {"seconds": float("nan")},
        {"actions": -1},
        {"retries": True},
        {"input_tokens": 1, "cached_input_tokens": 2},
    ],
)
def test_pilot_rejects_mismatched_or_invalid_results(change):
    rows = results()
    rows["cursor/B"].update(change)
    with pytest.raises(ValueError):
        pilot["summarize"](rows)


def test_pilot_requires_all_pairs():
    rows = results()
    del rows["cursor/A"]
    with pytest.raises(ValueError):
        pilot["summarize"](rows)


def test_pilot_rejects_duplicate_outcomes_and_linked_data(tmp_path):
    results_file = tmp_path / "results.json"
    results_file.write_text('{"cursor/A":{"business":false, "business":true}}', encoding="utf-8")
    with pytest.raises(ValueError, match="Duplicate"):
        pilot["read_results"](results_file)
    link = tmp_path / "alias.json"
    link.symlink_to(results_file)
    with pytest.raises(ValueError, match="regular"):
        pilot["read_results"](link)


def test_pilot_never_writes_to_enclosing_checkout(tmp_path):
    (tmp_path / ".git").mkdir()
    with pytest.raises(ValueError):
        pilot["prepare"](tmp_path / "nested")
    assert not (tmp_path / "nested").exists()
