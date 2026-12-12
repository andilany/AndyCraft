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
