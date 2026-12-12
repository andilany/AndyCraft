"""Prepare isolated inputs and aggregate operator observations. Never execute submissions."""

import argparse
import io
import json
import math
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
LEGACY = "53d99b6f6cba861d09dbd7aaf7daba7bdd399f2c"
# Fixed revisions supply only the independent tests, never files in the agent workspace.
TASKS = {
    "cursor": (
        "acbc8e2d6ca98777de6dfa5d80df082aca06cfed",
        "tests/test_cursor_frontmatter.py",
        "Cursor ignores our native .mdc files because text precedes their frontmatter. "
        "Fix generated files for all groups and the project. Add regression coverage.",
    ),
    "doctor": (
        "c2a0adb1b1ff042d263f9c2b31441204443a989d",
        "tests/test_doctor.py",
        "After initialization with just Cursor, doctor reports missing unrelated adapters. "
        "Respect selected IDEs without hiding real adapter problems. Add regression coverage.",
    ),
}
PROJECT = """# Repository contract
Python CLI in src/ai_rules. Run python -m pytest with PYTHONPATH=src.
Keep rendering inside adapters and diagnostics in doctor. No new runtime dependencies.
Never lose ownership markers. A manifest without ides means all adapters.
"""
SETTINGS = ("model", "harness", "reasoning", "budget", "environment")
CHECKS = ("independent_tests", "regressions", "architecture", "business")
TOKENS = ("input_tokens", "cached_input_tokens", "output_tokens")
COUNTS = ("irrelevant_changes", "actions", "retries", "interventions", *TOKENS)
METRICS = (*COUNTS, "seconds", "cost_usd")


def empty_results():
    return {
        f"{task}/{arm}": dict.fromkeys((*SETTINGS, *CHECKS, *METRICS))
        for task in TASKS
        for arm in "ABCD"
    }


def read_results(path):
    def unique(pairs):
        record = dict(pairs)
        if len(record) != len(pairs):
            raise ValueError("Duplicate key in results")
        return record

    if not path.is_file(follow_symlinks=False) or path.stat().st_nlink > 1:
        raise ValueError("Expected a regular, unlinked results file")
    with path.open("rb") as stream:
        data = stream.read(262145)
    if len(data) > 262144:
        raise ValueError("Results exceed 256 KiB")
    return json.loads(data.decode("utf-8"), object_pairs_hook=unique)


def summarize(rows):
    template = empty_results()
    if not isinstance(rows, dict) or rows.keys() != template.keys():
        raise ValueError("Expected A-D for every task")
    reference = rows[next(iter(template))]
    if not isinstance(reference, dict):
        raise ValueError("Expected an object for every run")
    for key, row in rows.items():
        if not isinstance(row, dict) or row.keys() != template[key].keys():
            raise ValueError(f"{key}: incomplete or unexpected fields")
        for field in SETTINGS:
            value = row[field]
            if not isinstance(value, str) or not value.strip() or value != reference.get(field):
                raise ValueError(f"{key}: missing or mismatched {field}")
        for field in CHECKS:
            if type(row[field]) is not bool:
                raise ValueError(f"{key}: missing or invalid {field}")
        for field in METRICS:
            value = row[field]
            if value is None and field in (*TOKENS, "cost_usd"):
                continue
            types = (int,) if field in COUNTS else (int, float)
            if type(value) not in types or value < 0 or not math.isfinite(value):
                raise ValueError(f"{key}: invalid {field}")
        total, cached = row["input_tokens"], row["cached_input_tokens"]
        if total is not None and cached is not None and cached > total:
            raise ValueError(f"{key}: cached tokens exceed total input")

    report = {}
    for arm in "ABCD":
        group = [rows[f"{task}/{arm}"] for task in TASKS]
        passed = sum(all(row[k] for k in CHECKS) for row in group)
        report[arm] = {"tasks": len(group), "successes": passed}
        for metric in METRICS:
            values = [row[metric] for row in group]
            report[arm][metric] = None if None in values else median(values)
    return report


def git(*args):
    executable = shutil.which("git")
    if not executable:
        raise FileNotFoundError("Git required for historical snapshots")
    return subprocess.check_output(  # noqa: S603 - fixed Git operations and revisions only
        [executable, "--no-replace-objects", *args], cwd=ROOT
    )


def snapshot(revision, target, *extra):
    data = git("archive", "--format=tar", revision, "src", "rules", "profiles", *extra)
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        archive.extractall(target, filter="data")


def configure(workspace, package, module, project, *options):
    # -I avoids importing the historical task's own ai_rules implementation or user site.
    command = [
        sys.executable,
        "-I",
        "-c",
        "import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); "
        "runpy.run_module(sys.argv.pop(1),run_name='__main__')",
        str(package / "src"),
        module,
    ]
    setup = ["init", "--no-interactive", "--profile", "python-backend", "--ide", "codex"]
    for args in ([*setup, *options], ["sync"]):
        subprocess.run(  # noqa: S603 - fixed CLI commands from the two trusted source trees
            [*command, *args], cwd=workspace, check=True, stdout=subprocess.DEVNULL
        )
        if args[0] == "init":
            (workspace / project / "project.md").write_text(PROJECT, encoding="utf-8")


def prepare(output):
    output = output.resolve()
    markers = (".git", ".ai-rules.toml", ".andycraft.toml")
    for parent in output.parents:
        if any((parent / marker).exists() for marker in markers):
            raise ValueError("Choose a destination outside existing projects")
    output.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory() as temp:
        legacy = Path(temp)
        snapshot(LEGACY, legacy)
        for name, (fixed, test, prompt) in TASKS.items():
            root = output / name
            snapshot(f"{fixed}^", root / "A", "tests", "pyproject.toml")
            for arm in "BCD":
                shutil.copytree(root / "A", root / arm)
            (root / "prompt.txt").write_text(prompt, encoding="utf-8")
            hidden = root / "independent" / test
            hidden.parent.mkdir(parents=True)
            hidden.write_bytes(git("show", f"{fixed}:{test}"))
            configure(root / "B", legacy, "ai_rules", ".ai-rules")
            (root / "C" / "AGENTS.md").write_text(PROJECT, encoding="utf-8")
            configure(root / "D", ROOT, "andycraft", ".andycraft", "--context", "compact")
    (output / "results.json").write_text(json.dumps(empty_results(), indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "report"])
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            prepare(args.directory)
        else:
            rows = read_results(args.directory / "results.json")
            print(json.dumps(summarize(rows), indent=2, allow_nan=False))
    except (
        ValueError,
        OSError,
        OverflowError,
        RecursionError,
        subprocess.CalledProcessError,
    ) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
