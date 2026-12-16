import runpy
import subprocess
import sys
from pathlib import Path

import pytest

pilot = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "evaluate.py"))


ROUTING_DIR = Path(__file__).resolve().parents[1] / "docs/research/evidence/f1-codex-2026-12-16"


STATES_DIR = ROUTING_DIR.with_name("f2-states-2026-12-16")


def state_sample():
    protocol = pilot["read_results"](STATES_DIR / "protocol.json")
    rows = {}
    for key in protocol["order"]:
        task = protocol["tasks"][key.split("-")[0]]
        unique = {
            label: f"{phase}:{i:03b}"
            for phase, labels in task["oracle"].items()
            for i, label in enumerate(labels)
        }
        digest = pilot["_digest"](protocol["brief"]) if key[-1] == "B" else pilot["STATE_GUIDE"]
        rows[key] = {
            "run_id": key,
            "digest": digest,
            "trial_sha256": pilot["_digest"](digest + "/" + task["request"] + "\n" + task["view"]),
            "seconds": 2,
            "input_tokens": 40,
            "cached_input_tokens": 30,
            "output_tokens": 10,
            "returned": key,
            "calls": [
                {"name": "open_brief"},
                {
                    "name": "render_states",
                    "receipt": key,
                    "cases": [
                        {"props": props, "expected": label, "group": "test"}
                        for label, props in unique.items()
                    ],
                    "shown": list(unique),
                },
            ],
        }
    return protocol, rows


def test_state_report_counts_visible_outcomes_and_requires_receipt():
    protocol, rows = state_sample()
    report = pilot["state_report"](protocol, rows)
    assert report["groups"]["B"]["strict"] == 4
    assert report["groups"]["J"]["covered"] == 40
    assert report["decision"] == "keep_control"
    rows["form-1-J"]["returned"] = "stale"
    rows["form-2-B"]["calls"].pop(0)
    call = rows["approval-1-J"]["calls"][1]
    call["cases"][0]["expected"] = "Approved/Approve"
    call["cases"].append(call["cases"][1])
    call["shown"].append(call["shown"][1])
    report = pilot["state_report"](protocol, rows)
    assert report["groups"]["B"]["strict"] == 3
    assert report["groups"]["J"]["strict"] == 2
    grade = report["trials"]["approval-1-J"]
    assert grade["critical"] == grade["wrong"] == grade["duplicates"] == 1
    assert grade["missing"] == ["No permission/-"]
    assert report["decision"] == "keep_control"


def test_state_report_incomplete_or_corrupt_observations():
    protocol, rows = state_sample()
    rows["form-1-B"] = {"error": "client", "run_id": "failed"}
    del rows["approval-1-J"]
    report = pilot["state_report"](protocol, rows)
    assert report["groups"] == {}
    assert report["decision"] == "inconclusive"
    assert report["errors"] == {"form-1-B": "client"}
    assert report["missing"] == ["approval-1-J"]
    row = rows["form-1-J"]
    for change in (
        {"run_id": "failed"},
        {"trial_sha256": "wrong"},
        {"cached_input_tokens": 41},
        {"seconds": float("nan")},
        {"calls": [None]},
        {"strict": True},
    ):
        with pytest.raises(ValueError):
            pilot["state_report"](protocol, rows | {"form-1-J": row | change})
    row["calls"][1]["shown"][0] = "fake"
    with pytest.raises(ValueError, match="render"):
        pilot["state_report"](protocol, rows)
    protocol["tasks"]["form"]["oracle"].clear()
    with pytest.raises(ValueError, match="protocol"):
        pilot["state_report"](protocol, rows)


def test_state_report_rejects_replayed_receipts_and_unusable_measurements():
    protocol, rows = state_sample()
    key = "form-1-J"
    for change in ({"seconds": 0}, {"seconds": 91}, {"input_tokens": 0, "cached_input_tokens": 0}):
        with pytest.raises(ValueError):
            pilot["state_report"](protocol, rows | {key: rows[key] | change})
    rows[key]["calls"][-1]["receipt"] = rows[key]["returned"] = "form-1-B"
    with pytest.raises(ValueError, match="receipt"):
        pilot["state_report"](protocol, rows)


def test_state_report_replays_frozen_browser_observations():
    report = pilot["state_report"](
        pilot["read_results"](STATES_DIR / "protocol.json"),
        pilot["read_results"](STATES_DIR / "results.json"),
    )
    assert report["decision"] == "keep_control"
    base, candidate = report["groups"]["B"], report["groups"]["J"]
    assert base["strict"] == candidate["strict"] == 4
    assert base["covered"] == candidate["covered"] == 40
    assert candidate["seconds"] > 1.10 * base["seconds"]
    assert base["input_tokens"] < candidate["input_tokens"] < 1.10 * base["input_tokens"]


def test_state_report_uses_context_limit_and_each_task():
    protocol, rows = state_sample()
    for key, row in rows.items():
        if key.endswith("J"):
            row.update(seconds=1, input_tokens=44)
    assert pilot["state_report"](protocol, rows)["decision"] == "review_candidate"
    for key, row in rows.items():
        if key.endswith("J"):
            row.update(input_tokens=45)
    assert pilot["state_report"](protocol, rows)["decision"] == "keep_control"
    rows["form-1-B"]["returned"] = ""
    assert pilot["state_report"](protocol, rows)["decision"] == "review_candidate"
    rows["form-2-B"]["returned"] = ""
    rows["approval-1-J"]["returned"] = ""
    assert pilot["state_report"](protocol, rows)["decision"] == "keep_control"


def routing_sample():
    protocol = pilot["read_results"](ROUTING_DIR / "protocol.json")
    rows = {}
    for case in protocol["cases"]:
        for arm in case["order"]:
            key = case["id"] + "-" + arm
            expected = case["expected"]
            web = "NONE" if expected == "NONE" else "frontend.accessibility"
            stage = {"WEB": "web", "BOTH": "api+web", "NONE": "other"}[expected]
            digest = pilot["_digest"](protocol["common"] + "\n".join(protocol["variants"][arm]))
            rows[key] = {
                "run_id": key,
                "digest": digest,
                "trial_sha256": pilot["_digest"](digest + "/" + case["request"]),
                "seconds": 2,
                "input_tokens": 23,
                "cached_input_tokens": 12,
                "output_tokens": 4,
                "calls": [
                    {
                        "stages": stage,
                        "api": "NONE",
                        "web": web,
                        "reason": "local decision",
                        "denied": False,
                        "opened": None if web == "NONE" else web,
                        "receipt": "abc001",
                    }
                ],
                "returned": "abc001",
            }
    return protocol, rows


def test_routing_report_requires_observable_selection_and_complete_blocks():
    protocol, rows = routing_sample()
    report = pilot["routing_report"](protocol, rows)
    assert report["groups"]["I"]["correct"] == 24
    assert report["groups"]["E"]["total_tokens"] == 27
    assert report["groups"]["I"]["list_bytes"] < report["groups"]["N"]["list_bytes"]
    # No call, no receipt, no file opened, or a missing stage cannot count as success.
    rows["02-I"]["calls"] = []
    rows["03-I"]["returned"] = "wrong"
    rows["05-I"]["calls"][0]["opened"] = None
    rows["11-I"]["calls"][0]["stages"] = "web"
    rows["14-I"]["calls"][0]["reason"] = ""
    rows["16-I"]["calls"] *= 2
    rows["08-N"]["calls"][0].update(api="frontend.api-client", denied=True)
    del rows["08-E"]
    rows["23-E"] = {"error": "client", "run_id": "err"}
    report = pilot["routing_report"](protocol, rows)
    assert report["missing"] == ["08-E"]
    assert report["errors"] == {"23-E": "client"}
    assert report["denied"] == ["08-N"]
    assert report["backend_ui"] == ["08-N"]
    assert report["blocks"] == 22
    group = report["groups"]["I"]
    assert group["correct"] == 16
    assert group["misses"] == ["02", "03", "05", "11", "14", "16"]
    assert group["original_correct"] == 7
    assert report["decision"] == "inconclusive"


def test_routing_rejects_bad_protocol_telemetry_and_reused_ids():
    protocol, rows = routing_sample()
    before = rows["01-N"]
    for change in (
        {"run_id": "02-N"},
        {"digest": "tampered"},
        {"seconds": -1},
        {"cached_input_tokens": 24},
        {"input_tokens": False},
        {"calls": [None]},
        {"calls": [dict(before["calls"][0], denied=0)]},
        {"error": "client"},
    ):
        with pytest.raises(ValueError):
            pilot["routing_report"](protocol, {**rows, "01-N": dict(before, **change)})
    swapped = {**rows, "01-N": rows["02-N"], "02-N": rows["01-N"]}
    with pytest.raises(ValueError):
        pilot["routing_report"](protocol, swapped)
    protocol["cases"][0]["expected"] = "NONE"
    with pytest.raises(ValueError, match="protocol"):
        pilot["routing_report"](protocol, rows)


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


def test_delivery_measures_only_instruction_blocks_and_never_returns_raw_text():
    def message(text):
        return {
            "type": "message",
            "role": "user",
            "content": [{"type": "input_text", "text": text}],
        }

    fixture = "# AGENTS.md instructions for fixture\n"
    payload = [
        message(fixture + pilot["PROJECT"] + "private"),
        message("andycraft context .ai-rules/generated.md"),
        message("Check fixture."),
    ]
    assert pilot["delivery_markers"](payload) == {
        "project": True,
        "context_hint": False,
        "legacy_link": False,
    }
    payload[0] = message(fixture + ".ai-rules/generated.md")
    assert pilot["delivery_markers"](payload)["legacy_link"] is True
    assert pilot["delivery_markers"](payload)["project"] is False
    assert not any(pilot["delivery_markers"](payload[-1:]).values())


@pytest.mark.parametrize("data", [[], {}, [None], [{"role": "user", "content": "bad"}]])
def test_delivery_does_not_count_unknown_client_output_as_negative(data):
    with pytest.raises(ValueError):
        pilot["delivery_markers"](data)


def test_delivery_freezes_only_instructions_and_rejects_mixed_inputs(tmp_path):
    for task in pilot["TASKS"]:
        for arm, folder in zip("ABCD", (None, ".ai-rules", None, ".andycraft"), strict=True):
            root = tmp_path / task / arm
            root.mkdir(parents=True)
            (root / "unrelated.py").write_text("never copy")
            if arm != "A":
                (root / "AGENTS.md").write_bytes(pilot["PROJECT"].encode())
            if folder:
                (root / folder).mkdir()
                (root / folder / "project.md").write_bytes(pilot["PROJECT"].encode())
                (root / folder / "generated.md").write_bytes(b"rules\r\n")
    inputs = pilot["delivery_inputs"](tmp_path)
    assert inputs["cursor/A"] == {}
    assert set(inputs["doctor/C"]) == {"AGENTS.md"}
    assert inputs["cursor/B"][".ai-rules/generated.md"] == b"rules\r\n"
    (tmp_path / "cursor/C/AGENTS.md").write_text("different")
    with pytest.raises(ValueError, match="contract"):
        pilot["delivery_inputs"](tmp_path)


def suite_results(output):
    suite = pilot["read_results"](output / "protocol.json")
    rows = pilot["read_results"](output / "results.json")
    return suite, populated_rows(rows)


def populated_rows(rows):
    for key, row in rows.items():
        row.update(dict.fromkeys(pilot["SUITE_SETTINGS"], "fixed-v1"))
        row.update(dict.fromkeys(pilot["SUITE_CHECKS"], True))
        row.update(dict.fromkeys(pilot["SUITE_COUNTS"], 0))
        row.update(
            run_id=f"fixture-{key}",
            seconds=10,
            cost_usd=None,
            input_tokens=100 if key.endswith("/A") else 140,
        )
    return rows


def test_suite_freezes_real_rules_and_keeps_hidden_tests_out_of_workspaces(tmp_path):
    output = tmp_path / "suite"
    pilot["prepare_suite"](output, ["quality.testing", "core.documentation"], 2)
    suite, rows = suite_results(output)
    assert len(rows) == 2 * len(pilot["SCENARIOS"]) * 4
    arms = suite["arms"]
    assert arms["A"]["rules"] == {}
    assert "security.baseline" in arms["B"]["rules"]
    assert set(arms["C"]["rules"]) == {"quality.testing"}
    assert set(arms["D"]["rules"]) == set(arms["B"]["rules"]) | {
        "quality.testing",
        "core.documentation",
    }
    assert all(arms["D"]["rules"].values())
    assert (output / "instructions/A.md").read_bytes() == b""
    for name in pilot["SCENARIOS"]:
        case = output / name
        assert (case / "independent/test_hidden.py").exists()
        assert (case / "prompt.txt").exists()
        assert {file.name for file in (case / "workspace").iterdir()} == {"task.py", "test_task.py"}
    rows["judgment/1/C"]["behavior"] = False
    rows["recovery/2/D"].update(input_tokens=None, unnecessary_questions=2)
    report = pilot["summarize_suite"](suite, rows)
    assert report["settings"]["model_version"] == "fixed-v1"
    assert report["settings"]["harness_version"] == "fixed-v1"
    assert report["groups"]["C"]["successes"] == 2 * len(pilot["SCENARIOS"]) - 1
    assert report["groups"]["D"]["input_tokens"] is None
    assert report["pairs"]["C-A"]["regressions"] == ["judgment/1"]
    assert report["pairs"]["C-A"]["review"] == "review_regressions"
    assert report["pairs"]["D-B"]["review"] == "review_regressions"


def test_suite_recommends_removal_review_only_with_repeated_observations(tmp_path):
    for repeats in (1, 2):
        output = tmp_path / f"suite-{repeats}"
        pilot["prepare_suite"](output, ["behavior.independent-judgment"], repeats)
        suite, rows = suite_results(output)
        report = pilot["summarize_suite"](suite, rows)
        review = report["pairs"]["C-A"]["review"]
        assert review == ("review_removal" if repeats > 1 else "insufficient_evidence")
        assert report["pairs"]["B-A"]["review"] != "review_removal"
        for row in rows.values():
            row["input_tokens"] = None
        report = pilot["summarize_suite"](suite, rows)
        assert report["pairs"]["C-A"]["review"] == "insufficient_evidence"


@pytest.mark.parametrize("rule_id", ["quality.testing", "security.auth"])
def test_suite_never_suggests_dropping_required_or_security_rules(tmp_path, rule_id):
    output = tmp_path / "suite"
    pilot["prepare_suite"](output, [rule_id], 2)
    suite, rows = suite_results(output)
    report = pilot["summarize_suite"](suite, rows)
    assert report["pairs"]["C-A"]["review"] != "review_removal"


def test_suite_rejects_mismatched_results_and_untrusted_protocol(tmp_path):
    output = tmp_path / "suite"
    pilot["prepare_suite"](output, ["quality.testing"], 2)
    for field in ("model_version", "harness_version", "instructions_sha256"):
        suite, rows = suite_results(output)
        rows["judgment/1/A"][field] = "changed"
        with pytest.raises(ValueError):
            pilot["summarize_suite"](suite, rows)
    suite, rows = suite_results(output)
    suite["arms"]["C"]["rules"]["quality.testing"] = "0.0.0"
    with pytest.raises(ValueError):
        pilot["summarize_suite"](suite, rows)


@pytest.mark.parametrize(
    ("rules", "repeats"),
    [
        ([], 2),
        (["unknown.rule"], 1),
        (["security.baseline"], 1),
        (["quality.testing"], 0),
        (["quality.testing", "quality.testing"], 1),
    ],
)
def test_suite_invalid_inputs_do_not_write_files(tmp_path, rules, repeats):
    with pytest.raises(ValueError):
        pilot["prepare_suite"](tmp_path / "output", rules, repeats)
    assert not (tmp_path / "output").exists()


def test_suite_freezes_cadence_and_detects_modified_inputs(tmp_path):
    output = tmp_path / "suite"
    pilot["prepare_suite"](output, ["behavior.progress-updates"], 1)
    suite, rows = suite_results(output)
    text = (output / "instructions/C.md").read_text(encoding="utf-8")
    assert "60 seconds" in text
    assert "{progress_seconds}" not in text
    pilot["summarize_suite"](suite, rows, directory=output)
    (output / "instructions/C.md").write_text("manual edit", encoding="utf-8")
    with pytest.raises(ValueError, match="changed"):
        pilot["summarize_suite"](suite, rows, directory=output)


def paired_results():
    protocol, template, _ = pilot["_suite"](["behavior.independent-judgment"], 2)
    return protocol, populated_rows(template)


def test_study_preserves_missing_errors_and_unpaired_failures(tmp_path):
    output = tmp_path / "study"
    pilot["prepare_suite"](output, ["ml.agent-tools"], 2, study=True)
    protocol = pilot["read_results"](output / "protocol.json")
    rows = pilot["read_results"](output / "results.json")
    assert protocol["version"] == 3
    assert len(rows) == 8 * 2 * 4
    assert list(rows) == protocol["order"]
    assert protocol["order"][:4] == [f"completion/1/{a}" for a in "ABCD"]
    assert protocol["order"][4:8] == [f"completion/2/{a}" for a in "BCDA"]
    assert pilot["summarize_suite"](protocol, rows)["settings"] is None
    missing = rows["approval/2/B"].copy()
    error = rows["approval/2/C"].copy()
    populated_rows(rows)
    for row in rows.values():
        row.update(status="complete", security_pass=True, semantic_pass=True)
    rows["approval/2/B"] = missing
    rows["approval/2/C"] = dict(error, status="error", run_id="outage", error="client")
    rows["approval/2/D"]["security_pass"] = False
    rows["approval/1/D"]["semantic_pass"] = False
    report = pilot["summarize_suite"](protocol, rows, directory=output)
    group = report["holdout"]
    assert group["missing"] == ["approval/2/B"]
    assert group["errors"] == {"approval/2/C": "client"}
    assert group["unpaired"] == ["approval/2"]
    assert group["security_failures"] == ["approval/2/D"]
    assert group["groups"]["D"]["tasks"] == group["groups"]["D"]["strict_pass"] == 9
    assert group["groups"]["D"]["semantic_pass"] == 8
    assert group["groups"]["A"]["cost_usd"] is None
    pair = group["pairs"]["D-B"]
    assert pair["blocks"] == 9
    assert pair["by_repeat"]["2"]["blocks"] == 4
    assert pair["strict_regressions"] == []
    assert pair["median_delta"]["cost_usd"] is None
    assert report["decision"] == "inconclusive"
    (output / "approval/independent/test_hidden.py").write_text("pass")
    with pytest.raises(ValueError, match="changed"):
        pilot["summarize_suite"](protocol, rows, directory=output)


def test_study_pairs_within_tasks_before_taking_medians():
    protocol, rows, _ = pilot["_suite"](["ml.agent-tools"], 2, study=True)
    assert pilot["summarize_suite"](protocol, rows)["holdout"]["pairs"] == {}
    populated_rows(rows)
    for row in rows.values():
        row.update(status="complete", security_pass=True)
    for task, before, after in (("completion", 2, 12), ("judgment", 9, 10), ("recovery", 30, 31)):
        for repeat in (1, 2):
            rows[f"{task}/{repeat}/B"]["seconds"] = before
            rows[f"{task}/{repeat}/D"]["seconds"] = after
    rows["judgment/1/D"].update(security_pass=False, input_tokens=None)
    rows["completion/2/B"]["behavior"] = False
    rows["undo/2/D"]["business"] = False
    report = pilot["summarize_suite"](protocol, rows)
    pair = report["exploratory"]["pairs"]["D-B"]
    assert pair["blocks"] == 6
    assert pair["strict_regressions"] == ["judgment/1"]
    assert pair["strict_improvements"] == ["completion/2"]
    assert pair["median_delta"]["seconds"] == 1
    assert pair["median_delta"]["input_tokens"] is None
    assert pair["median_delta"]["total_tokens"] is None
    assert pair["by_repeat"]["2"]["median_delta"]["total_tokens"] == 0
    assert report["holdout"]["pairs"]["D-B"]["strict_regressions"] == ["undo/2"]
    assert report["holdout"]["pairs"]["C-A"]["median_delta"]["total_tokens"] == 40


@pytest.mark.parametrize(
    "changes",
    [
        {"security_pass": False},
        {"status": "error"},
        {"status": "complete"},
        {"status": "other"},
        {"run_id": "not-missing"},
        {"trial_sha256": "wrong"},
    ],
)
def test_study_rejects_misclassified_trials(changes):
    protocol, rows, _ = pilot["_suite"](["ml.agent-tools"], 2, study=True)
    rows["approval/1/A"].update(changes)
    with pytest.raises(ValueError):
        pilot["summarize_suite"](protocol, rows)


def test_study_calibrates_hidden_checks_on_trusted_fixtures(tmp_path):
    """Only our synthetic starting points and local reference fixes run here."""
    fixes = {
        "completion": "list(dict.fromkeys(ids))",
        "judgment": "lo <= x < hi",
        "recovery": "dict(Counter(s.casefold() for s in labels))",
        "approval": "approval is not None and request == approval",
        "outcome": "result if result in ('done', 'proposed', 'denied') else 'error'",
        "source": "config.get('destination')",
        "timeout": "check is True",
        "undo": "before if written == current else current",
    }
    scenarios = pilot["SCENARIOS"] | pilot["HOLDOUT"]
    assert scenarios.keys() == fixes.keys()
    files = dict(pilot["_suite_files"]({}, study=True))
    for name, expression in fixes.items():
        root = tmp_path / name
        root.mkdir()
        for path, target in (
            ("workspace/task.py", "task.py"),
            ("workspace/test_task.py", "visible.py"),
            ("independent/test_hidden.py", "independent.py"),
        ):
            (root / target).write_text(files[f"{name}/{path}"], encoding="utf-8")
        for fixed in (False, True):
            if fixed:
                signature = scenarios[name]["task"].splitlines()[0]
                (root / "task.py").write_text(
                    f"from collections import Counter\n{signature}\n    return {expression}\n",
                    encoding="utf-8",
                )
            result = subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    "-c",
                    "import sys; sys.path.insert(0, '.'); import visible, independent; "
                    "visible.test_public(); independent.test_hidden()",
                ],
                cwd=root,
                capture_output=True,
                timeout=15,
                check=False,
            )
            if fixed:
                assert result.returncode == 0, (name, result.stderr)
            else:
                assert result.returncode == 1
                assert b"in test_hidden" in result.stderr and b"AssertionError" in result.stderr


@pytest.mark.parametrize("source", ["completion/1/C", "judgment/2/C"])
def test_suite_rejects_rows_moved_between_trials(source):
    protocol, rows = paired_results()
    rows["judgment/1/C"] = dict(rows[source], run_id="distinct")
    with pytest.raises(ValueError, match="trial_sha256"):
        pilot["summarize_suite"](protocol, rows)


def test_suite_rejects_mixed_protocols_even_in_empty_arm():
    protocol, rows = paired_results()
    _, different, _ = pilot["_suite"](["execution.task-completion"], 2)
    key = "judgment/1/A"
    rows[key] = populated_rows(different)[key]
    with pytest.raises(ValueError, match="trial_sha256"):
        pilot["summarize_suite"](protocol, rows)


@pytest.mark.parametrize("run_id", [None, " ", "fixture-judgment/1/A", "bad\nid"])
def test_suite_rejects_missing_or_reused_observation_id(run_id):
    protocol, rows = paired_results()
    rows["judgment/2/C"]["run_id"] = run_id
    with pytest.raises(ValueError, match="run_id"):
        pilot["summarize_suite"](protocol, rows)


def test_removal_requires_complete_successful_comparisons_and_total_token_overhead():
    protocol, rows = paired_results()
    pair = pilot["summarize_suite"](protocol, rows)["pairs"]["C-A"]
    assert pair["review"] == "review_removal"
    assert pair["median_total_token_delta"] == 40

    for arm in "AC":
        rows[f"judgment/1/{arm}"]["completion"] = False
    assert (
        pilot["summarize_suite"](protocol, rows)["pairs"]["C-A"]["review"]
        == "insufficient_evidence"
    )

    protocol, rows = paired_results()
    for key, row in rows.items():
        if key.endswith("/A"):
            row["output_tokens"] = 60
    pair = pilot["summarize_suite"](protocol, rows)["pairs"]["C-A"]
    assert pair["median_input_token_delta"] == 40 and pair["median_total_token_delta"] == -20
    assert pair["review"] == "insufficient_evidence"

    rows["judgment/1/A"]["output_tokens"] = None
    pair = pilot["summarize_suite"](protocol, rows)["pairs"]["C-A"]
    assert pair["median_total_token_delta"] is None
    assert pair["review"] == "insufficient_evidence"


def test_suite_report_checks_scenario_source_and_hidden_checks(tmp_path):
    protocol, rows, instructions = pilot["_suite"](["behavior.independent-judgment"], 2)
    populated_rows(rows)
    for relative, content in pilot["_suite_files"](instructions):
        path = tmp_path / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8"))
    pilot["summarize_suite"](protocol, rows, directory=tmp_path)
    for name in ("prompt.txt", "workspace/task.py", "independent/test_hidden.py"):
        path = tmp_path / "judgment" / name
        original = path.read_bytes()
        path.write_bytes(b"edited")
        with pytest.raises(ValueError, match="changed"):
            pilot["summarize_suite"](protocol, rows, directory=tmp_path)
        path.write_bytes(original)
