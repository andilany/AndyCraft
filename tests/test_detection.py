import json
from pathlib import Path

import pytest

from andycraft.detection import detect_project, suggest_extra_profiles, suggest_profile
from andycraft.models import Detection, DetectionConfidence
from andycraft.sync import init_project

FIXTURES = Path(__file__).parent / "fixtures" / "projects"


def detected(root: str) -> dict[str, tuple[DetectionConfidence, tuple[str, ...]]]:
    return {item.key: (item.confidence, item.evidence) for item in detect_project(FIXTURES / root)}


def test_fastapi_detection_and_profile() -> None:
    items = detected("fastapi")
    for key in ("python", "fastapi", "sqlalchemy", "alembic", "postgresql", "rabbitmq", "redis"):
        assert items[key][0] is DetectionConfidence.DETECTED
    assert suggest_profile(detect_project(FIXTURES / "fastapi")) == "fastapi-backend"


def test_django_detection_and_profile() -> None:
    items = detected("django")
    for key in ("python", "django", "django-modern-rest", "msgspec"):
        assert items[key][0] is DetectionConfidence.DETECTED
    assert suggest_profile(detect_project(FIXTURES / "django")) == "django-backend"


def test_frontend_detection() -> None:
    items = detected("fullstack")
    for key in ("nextjs", "react", "typescript"):
        assert items[key][0] is DetectionConfidence.DETECTED
    assert suggest_profile(detect_project(FIXTURES / "fullstack")) == "frontend-nextjs"


def test_ml_detection_suggests_extra_profile() -> None:
    detections = detect_project(FIXTURES / "ml")
    items = {item.key: item for item in detections}
    assert items["gpu-cuda"].confidence in {
        DetectionConfidence.DETECTED,
        DetectionConfidence.PROBABLE,
    }
    assert suggest_profile(detections) == "fastapi-backend"
    assert suggest_extra_profiles(detections) == ("ml-gpu-service",)


def test_ambiguous_rabbitmq_does_not_select_backend() -> None:
    detections = detect_project(FIXTURES / "ambiguous")
    items = {item.key: item for item in detections}
    assert items["rabbitmq"].confidence is DetectionConfidence.PROBABLE
    assert suggest_profile(detections) == ""


def test_python_agent_sdk_works_alongside_existing_stack(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\ndependencies = ["fastapi", "torch", "openai_agents[voice]>=0.1"]',
        encoding="utf-8",
    )
    detections = detect_project(tmp_path)
    items = {item.key: item for item in detections}
    for key in ("llm", "agent-tools"):
        assert items[key].confidence is DetectionConfidence.DETECTED
        assert items[key].evidence == ("pyproject.toml dependency: openai-agents",)
    assert suggest_profile(detections) == "fastapi-backend"
    assert suggest_extra_profiles(detections) == ("ml-gpu-service", "ai-app")


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("@google/genai", {"llm"}),
        ("@openai/agents", {"llm", "agent-tools"}),
        ("@modelcontextprotocol/sdk", {"agent-tools"}),
        ("@modelcontextprotocol/client", {"agent-tools"}),
        ("@modelcontextprotocol/server", {"agent-tools"}),
    ],
)
def test_javascript_ai_app_without_python_or_nextjs(
    tmp_path: Path, name: str, expected: set[str]
) -> None:
    (tmp_path / "package.json").write_text(
        json.dumps({"dependencies": {name: "*"}}), encoding="utf-8"
    )
    detections = detect_project(tmp_path)
    assert {item.key for item in detections} == expected
    assert suggest_profile(detections) == "ai-app"
    assert suggest_extra_profiles(detections) == ()


def test_explicit_ai_app_profile_is_not_its_own_extra(tmp_path: Path) -> None:
    (tmp_path / "package.json").write_text(
        '{"dependencies": {"next": "*", "ai": "*"}}', encoding="utf-8"
    )
    detections = detect_project(tmp_path)
    assert suggest_profile(detections) == "frontend-nextjs"
    assert suggest_extra_profiles(detections) == ("ai-app",)
    result = init_project(tmp_path, profile="ai-app", dry_run=True, ides=("codex",))
    assert result.selected_profiles == ("ai-app",)


def test_python_requirements_are_not_executed_or_echoed(tmp_path: Path) -> None:
    (tmp_path / "requirements.txt").write_text(
        "-r local.txt\n# mcp\nopenai-extra\nanthropic>=0.1  # dev dependencies\n",
        encoding="utf-8",
    )
    (tmp_path / "local.txt").write_text("openai-agents\n", encoding="utf-8")
    detections = detect_project(tmp_path)
    items = {item.key: item for item in detections}
    assert "agent-tools" not in items
    assert items["llm"].evidence == ("requirements.txt dependency: anthropic",)
    assert suggest_profile(detections) == "python-backend"
    assert suggest_extra_profiles(detections) == ("ai-app",)


def test_ambiguous_signals_do_not_select_an_ai_profile() -> None:
    detections = (Detection("llm", DetectionConfidence.PROBABLE),)
    assert suggest_profile(detections) == ""
    assert suggest_extra_profiles(detections) == ()


@pytest.mark.parametrize(
    ("python", "javascript"),
    [
        (b"project = 1", b"[]"),
        (b"dependency-groups = 0", b'{"dependencies": ["openai"]}'),
        (b"[project]\ndependencies = { openai = 1 }", b'{"dependencies": {"ai-tools": "*"}}'),
        (b"\xff", b"\xff"),
        (b"#" * 300_000 + b'\n[project]\ndependencies = ["openai"]', b"[" * 1500),
    ],
    ids=["root-shape", "groups-shape", "dependencies-shape", "invalid-utf8", "size-depth"],
)
def test_malformed_or_oversized_manifest_is_ignored(
    tmp_path: Path, python: bytes, javascript: bytes
) -> None:
    (tmp_path / "pyproject.toml").write_bytes(python)
    (tmp_path / "package.json").write_bytes(javascript)
    assert {item.key for item in detect_project(tmp_path)} == {"python"}


def test_project_profile_uses_evidence_without_echoing_file_contents(tmp_path: Path) -> None:
    from andycraft.detection import build_project_profile

    for folder in ("apps/site", "services/private-value", ".github/workflows", ".cursor/rules"):
        (tmp_path / folder).mkdir(parents=True)
    for path, content in (
        ("apps/site/package.json", '{"dependencies":{"vue":"*"},"devDependencies":{"vitest":"*"}}'),
        ("services/private-value/requirements.txt", "fastapi\npytest\npymongo\n"),
        ("services/private-value/AGENTS.md", "private-value"),
        (".github/workflows/check.yml", "private-value"),
        (".cursor/rules/site.mdc", "private-value"),
        ("CLAUDE.md", "private-value"),
        ("pnpm-workspace.yaml", "private-value"),
    ):
        (tmp_path / path).write_text(content, encoding="utf-8")
    profile = build_project_profile(
        tmp_path, harnesses=("codex", "gemini", "codex"), models=("some-model-v1",)
    )
    assert profile.harnesses == ("codex", "gemini")
    assert profile.models == ("some-model-v1",)
    assert profile.primary == "fullstack"
    assert "private-value" not in repr(profile)
    items = {d.key: d for d in profile.detections}
    assert {
        "vue",
        "vitest",
        "python",
        "fastapi",
        "pytest",
        "mongodb",
        "ci-cd",
        "layout.apps",
        "layout.services",
        "workspace",
        "instructions.agents",
        "instructions.cursor",
        "instructions.claude",
    } <= items.keys()
    assert items["fastapi"].evidence == ("services/*/requirements.txt dependency: fastapi",)
    assert items["instructions.agents"].confidence is DetectionConfidence.DETECTED
    assert not {"microservices", "production", "security-sensitive"} & items.keys()
    assert build_project_profile(tmp_path).harnesses == ()
    assert build_project_profile(tmp_path).models == ()


def test_detection_ignores_linked_workspaces_and_instruction_paths(tmp_path: Path) -> None:
    root = tmp_path / "project"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "requirements.txt").write_text("django", encoding="utf-8")
    (outside / "rules").mkdir()
    (outside / "rules" / "outside.mdc").touch()
    (root / "backend").symlink_to(outside, target_is_directory=True)
    (root / ".cursor").symlink_to(outside, target_is_directory=True)
    (root / "requirements.txt").hardlink_to(outside / "requirements.txt")
    assert not {"django", "instructions.cursor", "layout.backend"} & {
        d.key for d in detect_project(root)
    }


@pytest.mark.parametrize(
    ("name", "text", "profile", "keys"),
    [
        (
            "package.json",
            '{"dependencies":{"express":"*","pg":"*"}}',
            "backend",
            {"express", "postgresql"},
        ),
        (
            "package.json",
            '{"dependencies":{"react":"*","jest":"*"}}',
            "frontend",
            {"react", "jest"},
        ),
        ("go.mod", "module example", "", {"go"}),
        (".gitlab-ci.yml", "", "devops", {"ci-cd"}),
        ("Cargo.toml", "", "", {"rust"}),
    ],
)
def test_portable_stack_suggestions(
    tmp_path: Path, name: str, text: str, profile: str, keys: set[str]
) -> None:
    (tmp_path / name).write_text(text, encoding="utf-8")
    detected_stack = detect_project(tmp_path)
    assert keys <= {d.key for d in detected_stack}
    assert suggest_profile(detected_stack) == profile


def test_init_does_not_render_untrusted_signals_or_guess_a_gpu(tmp_path: Path) -> None:
    payload = "UNTRUSTED_OUTPUT"
    (tmp_path / "package.json").write_text(
        json.dumps({"dependencies": {"react": payload}, "scripts": {"test": payload}}),
        encoding="utf-8",
    )
    (tmp_path / "requirements.txt").write_text(f"fastapi @ {payload}\n", encoding="utf-8")
    (tmp_path / "Dockerfile").write_text(f"# Example only, CUDA {payload}\n", encoding="utf-8")
    (tmp_path / "Jenkinsfile").write_text(payload, encoding="utf-8")
    result = init_project(tmp_path, profile=None, dry_run=True, ides=("codex",))
    assert result.selected_profiles == ("fullstack",)
    assert payload not in repr(result)
    assert not (tmp_path / ".andycraft.toml").exists()


def test_workspace_limit_is_order_independent_and_language_probes_are_static(
    tmp_path: Path,
) -> None:
    for index in range(17):
        project = tmp_path / "packages" / f"site{index}"
        project.mkdir(parents=True)
        (project / "requirements.txt").write_text("django", encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "hidden-name.java").write_text("private", encoding="utf-8")
    (tmp_path / "package.json").write_text('{"workspaces":["packages/*"]}', encoding="utf-8")
    (tmp_path / "pyproject.toml").write_text("[tool.pytest.ini_options]", encoding="utf-8")
    signals = detect_project(tmp_path)
    keys = {d.key for d in signals}
    assert {"java", "pytest", "workspace", "layout.packages"} <= keys
    assert "django" not in keys
    assert "hidden-name" not in repr(signals)


def test_init_records_confirmed_mappings_only(tmp_path: Path) -> None:
    from andycraft.manifest import load_manifest

    dependencies = [
        "mongodb",
        "react",
        "typescript",
        "tailwindcss",
        "zustand",
        "@tanstack/react-query",
    ]
    (tmp_path / "package.json").write_text(
        json.dumps({"dependencies": dict.fromkeys(dependencies, "*")}), encoding="utf-8"
    )
    (tmp_path / "Jenkinsfile").touch()
    (tmp_path / "k8s").mkdir()
    (tmp_path / "compose.yaml").write_text("services:\n  rabbitmq: {}\n", encoding="utf-8")
    init_project(tmp_path, profile=None, dry_run=False, ides=("codex",))
    manifest = load_manifest(tmp_path / ".andycraft.toml")
    assert manifest.profile == "frontend"
    assert manifest.data == {"mongodb": True}
    assert manifest.infrastructure == {"ci_cd": True, "compose": True}
    assert manifest.messaging == {}
    assert manifest.frontend == {
        "react": True,
        "typescript": True,
        "tailwind": True,
        "zustand": True,
        "tanstack_query": True,
    }
