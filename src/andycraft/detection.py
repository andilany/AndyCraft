from __future__ import annotations

import json
import os
import re
import tomllib
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import islice
from pathlib import Path

from andycraft.errors import SafetyError
from andycraft.filesystem import read_project_input
from andycraft.models import Detection, DetectionConfidence

_MAX_TEXT = 256 * 1024
_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+(?=$|[\s\[<>=!~;@])")
_PYTHON_SIGNALS = {
    **{
        name: (name,)
        for name in (
            "fastapi",
            "django",
            "django-modern-rest",
            "flask",
            "msgspec",
            "pydantic",
            "sqlalchemy",
            "alembic",
            "redis",
            "celery",
            "pytest",
            "ruff",
            "bandit",
            "mypy",
        )
    },
    "aio-pika": ("aio-pika", "rabbitmq"),
    "aiormq": ("aiormq", "rabbitmq"),
    "kafka-python": ("kafka",),
    "aiokafka": ("kafka",),
    "pymongo": ("mongodb",),
    "motor": ("mongodb",),
    "pymysql": ("mysql",),
    **{name: ("postgresql",) for name in ("asyncpg", "psycopg", "psycopg2", "psycopg2-binary")},
    "openai": ("llm",),
    "anthropic": ("llm",),
    "google-genai": ("llm",),
    "openai-agents": ("llm", "agent-tools"),
    "claude-agent-sdk": ("llm", "agent-tools"),
    "mcp": ("agent-tools",),
}
_JAVASCRIPT_SIGNALS = {
    **{
        name: (name,)
        for name in (
            "react",
            "vue",
            "svelte",
            "typescript",
            "zustand",
            "zod",
            "express",
            "fastify",
            "jest",
            "vitest",
            "mocha",
            "cypress",
            "playwright",
            "redis",
            "mongodb",
        )
    },
    "next": ("nextjs",),
    "@tanstack/react-query": ("tanstack-query",),
    "@playwright/test": ("playwright",),
    "@angular/core": ("angular",),
    "tailwindcss": ("tailwind",),
    "pg": ("postgresql",),
    "mysql2": ("mysql",),
    "mongoose": ("mongodb",),
    "openai": ("llm",),
    "@anthropic-ai/sdk": ("llm",),
    "@google/genai": ("llm",),
    "ai": ("llm",),
    "@openai/agents": ("llm", "agent-tools"),
    "@anthropic-ai/claude-agent-sdk": ("llm", "agent-tools"),
    "@modelcontextprotocol/sdk": ("agent-tools",),
    "@modelcontextprotocol/client": ("agent-tools",),
    "@modelcontextprotocol/server": ("agent-tools",),
}
_CONFIG_FILES = {
    "go.mod": "go",
    "Cargo.toml": "rust",
    "Gemfile": "ruby",
    "composer.json": "php",
    "tsconfig.json": "typescript",
    "pytest.ini": "pytest",
    "alembic.ini": "alembic",
    "manage.py": "django",
    "pnpm-workspace.yaml": "workspace",
    "go.work": "workspace",
    ".gitlab-ci.yml": "ci-cd",
    "azure-pipelines.yml": "ci-cd",
    "Jenkinsfile": "ci-cd",
    "AGENTS.md": "instructions.agents",
    "AGENTS.override.md": "instructions.codex",
    "CLAUDE.md": "instructions.claude",
    "GEMINI.md": "instructions.gemini",
    ".rules": "instructions.zed",
    ".cursorrules": "instructions.cursor",
    ".github/copilot-instructions.md": "instructions.copilot",
}
_RULE_DIRECTORIES = {
    ".github/workflows": ("ci-cd", (".yml", ".yaml")),
    ".github/instructions": ("instructions.copilot", (".instructions.md",)),
    ".claude/rules": ("instructions.claude", (".md",)),
    ".cursor/rules": ("instructions.cursor", (".mdc", ".md")),
    ".agents/rules": ("instructions.antigravity", (".md",)),
}
_LANGUAGES = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".cs": "csharp",
    ".go": "go",
    ".rs": "rust",
    ".kt": "kotlin",
    ".rb": "ruby",
    ".php": "php",
    ".swift": "swift",
    ".tf": "terraform",
}


@dataclass(frozen=True, slots=True)
class ProjectProfile:
    """Observed signals and explicit client preferences, separate from inferred profiles."""

    detections: tuple[Detection, ...]
    primary: str
    extras: tuple[str, ...]
    harnesses: tuple[str, ...]
    models: tuple[str, ...]


def _dep_name(value: str) -> str:
    match = _NAME_RE.match(value.strip())
    return re.sub(r"[-_.]+", "-", match.group(0)).lower() if match else ""


def _bounded_text(path: Path) -> str:
    try:
        if not path.is_file(follow_symlinks=False):
            return ""
        return read_project_input(path.parent, path, max_bytes=_MAX_TEXT).removeprefix("\ufeff")
    except (OSError, UnicodeDecodeError, SafetyError):
        return ""


def _directory(path: Path) -> bool:
    return path.is_dir(follow_symlinks=False) and not path.is_junction()


def _entries(path: Path, limit: int = 256) -> tuple[Path, ...]:
    # Never sample an OS-dependent subset of a large directory.
    if not _directory(path):
        return ()
    try:
        with os.scandir(path) as iterator:
            names = [entry.name for entry in islice(iterator, limit + 1)]
    except OSError:
        return ()
    return tuple(path / name for name in sorted(names)) if len(names) <= limit else ()


def _locations(root: Path) -> Iterator[tuple[Path, str]]:
    yield root, ""
    for folder in ("frontend", "backend", "client", "server", "api", "web"):
        if _directory(root / folder):
            yield root / folder, f"{folder}/"
    for folder in ("apps", "services", "packages"):
        for item in _entries(root / folder, limit=16):
            if not item.name.startswith(".") and _directory(item):
                yield item, f"{folder}/*/"


def _read_pyproject(root: Path) -> tuple[set[str], bool]:
    try:
        data = tomllib.loads(_bounded_text(root / "pyproject.toml"))
    except (ValueError, RecursionError):
        return set(), False
    project = data.get("project")
    groups = data.get("dependency-groups")
    result: set[str] = set()
    if isinstance(project, dict) and isinstance(deps := project.get("dependencies"), list):
        result.update(_dep_name(item) for item in deps if isinstance(item, str))
    if isinstance(groups, dict):
        for group in groups.values():
            if isinstance(group, list):
                result.update(_dep_name(item) for item in group if isinstance(item, str))
    tools = data.get("tool")
    return result, isinstance(tools, dict) and isinstance(tools.get("pytest"), dict)


def _read_package(root: Path) -> tuple[set[str], bool]:
    try:
        data = json.loads(_bounded_text(root / "package.json"))
    except (ValueError, RecursionError):
        return set(), False
    if not isinstance(data, dict):
        return set(), False
    result: set[str] = set()
    for section in ("dependencies", "devDependencies"):
        values = data.get(section, {})
        if isinstance(values, dict):
            result.update(key.lower() for key, spec in values.items() if isinstance(spec, str))
    workspaces = data.get("workspaces")
    if isinstance(workspaces, dict):
        workspaces = workspaces.get("packages")
    return result, isinstance(workspaces, list) and any(
        isinstance(value, str) and value.strip() for value in workspaces
    )


def _signals(root: Path, prefix: str) -> Iterator[tuple[str, DetectionConfidence, str]]:
    detected = DetectionConfidence.DETECTED
    probable = DetectionConfidence.PROBABLE
    pydeps, pytest = _read_pyproject(root)
    jsdeps, workspace = _read_package(root)
    if pytest:
        yield "pytest", detected, f"{prefix}pyproject.toml#tool.pytest"
    if workspace:
        yield "workspace", detected, f"{prefix}package.json#workspaces"
    for filename in ("pyproject.toml", "requirements.txt"):
        if (root / filename).is_file(follow_symlinks=False):
            yield "python", detected, f"{prefix}{filename}"

    # Known dependency names only. Do not follow includes or echo URLs, scripts or package names.
    requirements = {
        _dep_name(line) for line in _bounded_text(root / "requirements.txt").splitlines()
    }
    for source, deps, mapping in (
        ("pyproject.toml", pydeps, _PYTHON_SIGNALS),
        ("requirements.txt", requirements, _PYTHON_SIGNALS),
        ("package.json", jsdeps, _JAVASCRIPT_SIGNALS),
    ):
        for dep in sorted(deps.intersection(mapping)):
            for signal in mapping[dep]:
                yield signal, detected, f"{prefix}{source} dependency: {dep}"
        if source != "package.json":
            for dep in sorted(
                deps.intersection({"torch", "tensorflow", "onnxruntime-gpu", "cupy"})
            ):
                yield "ml", detected, f"{prefix}{source} ML dependency: {dep}"
                yield "gpu-cuda", probable, f"{prefix}{source} GPU-capable ML dependency: {dep}"

    for filename, key in _CONFIG_FILES.items():
        path = root / filename
        if path.parent != root and not _directory(path.parent):
            continue
        if path.is_file(follow_symlinks=False):
            yield key, detected, f"{prefix}{filename}"
    for directory, (key, suffixes) in _RULE_DIRECTORIES.items():
        path = root / directory
        if _directory(path.parent) and any(
            file.name.endswith(suffixes) and file.is_file(follow_symlinks=False)
            for file in _entries(path)
        ):
            yield key, detected, f"{prefix}{directory}/"

    for location in ("", "src"):
        for item in _entries(root / location):
            suffix = item.suffix.lower()
            if suffix in _LANGUAGES and item.is_file(follow_symlinks=False):
                folder = "src/" if location else ""
                yield _LANGUAGES[suffix], detected, f"{prefix}{folder}*{suffix}"

    for name in (
        "Dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
        "compose.yml",
        "compose.yaml",
    ):
        path = root / name
        if not path.is_file(follow_symlinks=False):
            continue
        text = "\n".join(
            line.partition("#")[0] for line in _bounded_text(path).lower().splitlines()
        )
        if "rabbitmq" in text:
            yield "rabbitmq", probable, f"{prefix}{name} contains: rabbitmq"
        if re.search(r"(?m)^\s*(?:from\s+|image:\s*['\"]?)nvidia/cuda(?:[:@]|\s|$)", text):
            yield "gpu-cuda", detected, f"{prefix}{name} contains CUDA image"
        elif "cuda" in text:
            yield "gpu-cuda", probable, f"{prefix}{name} mentions CUDA"
        yield "docker" if name == "Dockerfile" else "docker-compose", detected, f"{prefix}{name}"

    for directory, key in (
        ("helm", "helm"),
        ("charts", "helm"),
        ("k8s", "kubernetes"),
        ("kubernetes", "kubernetes"),
    ):
        if _directory(root / directory):
            yield key, probable, f"{prefix}{directory}/"

    for directory in ("src", "tests", "apps", "services", "packages", "backend", "frontend"):
        if _directory(root / directory):
            yield f"layout.{directory}", detected, f"{prefix}{directory}/"


def detect_project(root: Path) -> tuple[Detection, ...]:
    evidence: dict[str, set[str]] = {}
    confirmed: set[str] = set()
    for path, prefix in _locations(root.resolve()):
        for key, confidence, detail in _signals(path, prefix):
            evidence.setdefault(key, set()).add(detail)
            if confidence is DetectionConfidence.DETECTED:
                confirmed.add(key)
    return tuple(
        Detection(
            key,
            DetectionConfidence.DETECTED if key in confirmed else DetectionConfidence.PROBABLE,
            tuple(sorted(evidence[key])),
        )
        for key in sorted(evidence)
    )


def build_project_profile(
    root: Path, *, harnesses: Sequence[str] = (), models: Sequence[str] = ()
) -> ProjectProfile:
    detections = detect_project(root)
    primary = suggest_profile(detections)
    return ProjectProfile(
        detections=detections,
        primary=primary,
        extras=suggest_extra_profiles(detections, primary=primary),
        harnesses=tuple(dict.fromkeys(harnesses)),
        models=tuple(dict.fromkeys(models)),
    )


def _is_detected(detections: Sequence[Detection], key: str) -> bool:
    return any(
        item.key == key and item.confidence is DetectionConfidence.DETECTED for item in detections
    )


def _has_ai_sdk(detections: Sequence[Detection]) -> bool:
    return _is_detected(detections, "llm") or _is_detected(detections, "agent-tools")


def suggest_profile(detections: Sequence[Detection]) -> str:
    keys = {d.key for d in detections if d.confidence is DetectionConfidence.DETECTED}
    frontend = keys & {"nextjs", "react", "angular", "vue", "svelte"}
    backend = keys & {"fastapi", "django", "express", "fastify", "flask"}
    if {"nextjs", "fastapi"} <= keys:
        return "fullstack-python"
    if frontend and backend:
        return "fullstack"
    if "fastapi" in keys:
        return "fastapi-backend"
    if "django" in keys:
        return "django-backend"
    if "nextjs" in keys:
        return "frontend-nextjs"
    if backend:
        return "backend"
    if frontend:
        return "frontend"
    if "ml" in keys:
        return "ml-ai"
    if "python" in keys:
        return "python-backend"
    if _has_ai_sdk(detections):
        return "ai-app"
    if keys & {"ci-cd", "terraform"}:
        return "devops"
    return ""


def suggest_extra_profiles(
    detections: Sequence[Detection], *, primary: str | None = None
) -> tuple[str, ...]:
    if primary is None:
        primary = suggest_profile(detections)
    has_backend = _is_detected(detections, "fastapi") or _is_detected(detections, "python")
    has_gpu = _is_detected(detections, "gpu-cuda") or _is_detected(detections, "ml")
    profiles = []
    if has_backend and has_gpu and primary not in {"ml-gpu-service", "ml-ai", "minimal"}:
        profiles.append("ml-gpu-service")
    if _has_ai_sdk(detections) and primary not in {"ai-app", "minimal"}:
        profiles.append("ai-app")
    return tuple(profiles)


def render_detection_report(root: Path, *, detections: tuple[Detection, ...] | None = None) -> str:
    if detections is None:
        detections = detect_project(root)
    lines = ["Detected project stack:"]
    if not detections:
        lines.append("  no supported signals detected")
    for item in detections:
        evidence = "; ".join(item.evidence)
        lines.append(f"  {item.key}: {item.confidence.value} ({evidence})")
    primary = suggest_profile(detections)
    extras = suggest_extra_profiles(detections, primary=primary)
    lines.append(f"Suggested primary profile: {primary or 'none'}")
    if extras:
        lines.append(f"Suggested extra profiles: {', '.join(extras)}")
    return "\n".join(lines) + "\n"
