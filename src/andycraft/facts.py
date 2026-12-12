"""Local observations and explicit source references for user-owned project knowledge."""

import hashlib
import json
import ntpath
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from andycraft.detection import detect_project
from andycraft.errors import ConfigurationError, SafetyError
from andycraft.filesystem import read_project_input
from andycraft.models import DoctorFinding

_LIMIT = 256 * 1024
_MARKER = re.compile(r"<!-- andycraft:source (\S+) sha256=([a-f0-9]{64}) -->")
_SENSITIVE = re.compile(
    r"(?:^|[./_-])(?:secrets?|credentials?|passwords?|private[_-]?key|tokens?|api[_-]?keys?|"
    r"id_rsa|id_ed25519|env)(?:[./_-]|$)",
    re.IGNORECASE,
)
_TEXT = re.compile(
    r"\.(?:mdx?|rst|txt|toml|ya?ml|json|ini|cfg|pyi?|[jt]sx?|[cm]js|rs|go|java|kt|"
    r"rb|php|cs|swift|c|h|cpp|sh|ps1|sql)"
)


@dataclass(frozen=True, slots=True)
class Fact:
    key: str
    confidence: str
    evidence: tuple[str, ...]


def _section(root: Path, filename: str, section: str) -> dict[str, object]:
    try:
        text = read_project_input(root, root / filename, max_bytes=_LIMIT).removeprefix("\ufeff")
        data = tomllib.loads(text) if filename.endswith(".toml") else json.loads(text)
    except (OSError, ValueError, RecursionError, SafetyError):
        # Optional probes cannot establish a fact from unreadable or malformed inputs.
        return {}
    value = data.get(section) if isinstance(data, dict) else None
    return value if isinstance(value, dict) else {}


def discover_facts(root: Path) -> tuple[Fact, ...]:
    """Report only known names and evidence, never script bodies or arbitrary config values."""
    facts = [
        Fact(d.key, d.confidence.value, d.evidence)
        for d in detect_project(root)
        if d.key != "python"
    ]
    python_inputs = tuple(
        name
        for name in ("pyproject.toml", "requirements.txt")
        if (root / name).is_file(follow_symlinks=False)
    )
    if python_inputs:
        facts.append(Fact("python", "detected", python_inputs))
    tools = _section(root, "pyproject.toml", "tool")
    for tool in ("ruff", "pytest", "mypy", "pyright", "bandit", "black", "isort", "coverage"):
        if isinstance(tools.get(tool), dict):
            facts.append(Fact(f"config.{tool}", "detected", (f"pyproject.toml#tool.{tool}",)))
    scripts = _section(root, "package.json", "scripts")
    for name in ("test", "lint", "build"):
        if isinstance(scripts.get(name), str):
            facts.append(Fact(f"script.{name}", "detected", (f"package.json#scripts.{name}",)))
    for key, paths in (
        ("tests", ("tests",)),
        ("adr", ("docs/adr", "adr")),
        ("workflows", (".github/workflows",)),
    ):
        evidence = tuple(
            f"{path}/"
            for path in paths
            if all(
                item.is_dir(follow_symlinks=False) and not item.is_junction()
                for item in ((root / path).parent, root / path)
            )
        )
        if evidence:
            facts.append(Fact(f"directory.{key}", "detected", evidence))
    return tuple(sorted(facts, key=lambda fact: fact.key))


def _source_path(root: Path, source: str) -> Path:
    # These outputs can embed project.md, including the marker itself.
    if source.casefold() in {"agents.md", ".github/copilot-instructions.md"}:
        raise SafetyError("Cannot pin an output containing its own hash")
    if len(source) > 240 or _SENSITIVE.search(source):
        raise SafetyError("Unsupported source path")
    for index, part in enumerate(source.split("/")):
        if index == 0 and part == ".github":
            continue
        if not re.fullmatch(r"[\w-][\w.-]*", part) or ntpath.isreserved(part):
            raise SafetyError("Unsupported source path")
    path = root / source
    if not _TEXT.fullmatch(path.suffix.lower()) and path.name not in {"Dockerfile", "Makefile"}:
        raise SafetyError("Unsupported source type")
    return path


def _digest(root: Path, path: Path) -> str:
    text = read_project_input(root, path, max_bytes=_LIMIT)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def source_marker(root: Path, source: str) -> str:
    try:
        digest = _digest(root, _source_path(root, source))
    except (OSError, UnicodeError, SafetyError):
        raise ConfigurationError("Source must be a readable, permitted project text file") from None
    return f"<!-- andycraft:source {source} sha256={digest} -->"


def check_sources(root: Path, project_text: str) -> tuple[DoctorFinding, ...]:
    """Detect drift, not semantic truth. A source comment occupies its own line."""
    findings: list[DoctorFinding] = []
    seen: dict[Path, str] = {}
    count = 0
    for number, line in enumerate(project_text.splitlines(), start=1):
        if "andycraft:source" not in line.casefold():
            continue
        count += 1
        if count > 32:
            findings.append(DoctorFinding("ERROR", "source_invalid", "Maximum 32 source markers"))
            break
        invalid = DoctorFinding("ERROR", "source_invalid", f"Invalid source at line {number}")
        match = _MARKER.fullmatch(line.strip())
        if not match:
            findings.append(invalid)
            continue
        source, expected = match.groups()
        try:
            path = _source_path(root, source)
            if path in seen:
                if seen[path] != expected:
                    findings.append(
                        DoctorFinding("ERROR", "source_conflict", f"Conflicting hashes: {source}")
                    )
                continue
            current = _digest(root, path)
        except FileNotFoundError:
            findings.append(DoctorFinding("WARN", "source_missing", f"Missing source: {source}"))
        except (OSError, UnicodeError, SafetyError):
            findings.append(invalid)
            continue
        else:
            if current != expected:
                findings.append(DoctorFinding("WARN", "source_changed", f"Review source: {source}"))
        seen[path] = expected
    return tuple(findings)
