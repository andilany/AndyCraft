"""Opt-in local diagnostics over a Codex skills/list response. No client invocation."""

import json
import re
from pathlib import Path

from andycraft.errors import SafetyError
from andycraft.filesystem import read_project_input
from andycraft.models import DoctorFinding


def _unique(items: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Duplicate key")
    return result


def _absolute(value: object) -> Path:
    if not isinstance(value, str) or not value.isprintable():
        raise ValueError("Invalid path")
    path = Path(value)
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("Expected an absolute local path")
    # Never resolve or access paths from a report, including UNC paths.
    return path


def _reject_constant(_value: str) -> None:
    raise ValueError("Invalid JSON number")


def _enabled(text: str, cwd: Path) -> dict[str, dict[Path, int]]:
    payload = json.loads(text, object_pairs_hook=_unique, parse_constant=_reject_constant)
    if not isinstance(payload, dict) or "error" in payload:
        raise ValueError("Expected a successful response")
    if "result" in payload and "data" in payload:
        raise ValueError("Ambiguous response")
    result = payload.get("result", payload)
    if not isinstance(result, dict) or not isinstance(result.get("data"), list):
        raise ValueError("Expected a list of working directories")
    matches = []
    for group in result["data"]:
        if not isinstance(group, dict):
            raise ValueError("Invalid entry")
        if _absolute(group.get("cwd")) == cwd:
            matches.append(group)
    if len(matches) != 1 or matches[0].get("errors") != []:
        raise ValueError("Missing, ambiguous or incomplete discovery")
    rows = matches[0].get("skills")
    if not isinstance(rows, list):
        raise ValueError("Expected a list of skills")
    seen: dict[Path, tuple[str, str, bool]] = {}
    enabled: dict[str, dict[Path, int]] = {}
    for number, row in enumerate(rows, 1):
        if not isinstance(row, dict) or not isinstance(row.get("enabled"), bool):
            raise ValueError("Invalid skill status")
        name, scope = row.get("name"), row.get("scope")
        if not isinstance(name, str) or not re.fullmatch(
            r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,127}", name
        ):
            raise ValueError("Unsupported skill name")
        if not isinstance(scope, str) or not scope.strip():
            raise ValueError("Missing scope")
        path = _absolute(row.get("path"))
        identity = (name, scope, row["enabled"])
        if seen.setdefault(path, identity) != identity:
            raise ValueError("Inconsistent discovery for the same path")
        if row["enabled"]:
            enabled.setdefault(name, {}).setdefault(path, number)
    return enabled


def check_codex_skills(snapshot: Path, cwd: Path) -> tuple[DoctorFinding, ...]:
    path = snapshot.absolute()
    try:
        text = read_project_input(path.parent, path, max_bytes=256 * 1024)
        enabled = _enabled(text, cwd)
    except (OSError, ValueError, RecursionError, SafetyError):
        return (
            DoctorFinding(
                "ERROR",
                "codex_skills_invalid",
                "Use a fresh Codex skills/list JSON result for this working directory "
                "without discovery errors (regular UTF-8 file up to 256 KiB).",
            ),
        )

    findings = []
    for name, entries in sorted(enabled.items()):
        if len(entries) > 1:
            numbers = ", ".join(map(str, entries.values()))
            findings.append(
                DoctorFinding(
                    "WARN",
                    "duplicate_codex_skill",
                    f"Codex skills/list shows {name} enabled at distinct paths "
                    f"(rows {numbers} for this cwd). Review the paths and disable the "
                    "unwanted entry in Codex before refreshing the snapshot.",
                )
            )
    if not findings:
        findings.append(
            DoctorFinding(
                "INFO",
                "codex_skills_checked",
                f"No duplicate enabled names among {len(enabled)} enabled skills "
                "in this Codex snapshot. Activation was not checked.",
            )
        )
    return tuple(findings)
