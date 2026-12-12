from pathlib import Path

from andycraft.project import ProjectPaths
from andycraft.project_instructions import (
    PROJECT_INCOMPLETE_MARKER,
    PROJECT_INSTRUCTIONS_TEMPLATE,
    is_project_incomplete,
    project_onboarding_prompt,
)


def test_project_template_is_structured_and_incomplete() -> None:
    assert PROJECT_INSTRUCTIONS_TEMPLATE.startswith(PROJECT_INCOMPLETE_MARKER)
    for heading in (
        "## Project purpose",
        "## Architecture and boundaries",
        "## Development workflow",
        "## Testing and verification",
        "## Business constraints",
        "## Operational constraints",
        "## Changes requiring explicit approval",
    ):
        assert heading in PROJECT_INSTRUCTIONS_TEMPLATE


def test_project_incomplete_marker_is_the_status_contract() -> None:
    assert is_project_incomplete(None)
    assert is_project_incomplete(PROJECT_INSTRUCTIONS_TEMPLATE)
    assert not is_project_incomplete("# Project\n\nConfirmed project rules.\n")


def test_onboarding_prompt_requires_user_confirmation_and_no_invented_decisions(
    tmp_path: Path,
) -> None:
    prompt = project_onboarding_prompt(ProjectPaths(tmp_path))
    assert "Ask me focused questions" in prompt
    assert "Do not invent business requirements or architectural decisions" in prompt
    assert "after I confirm" in prompt
    assert ".andycraft/project.md" in prompt
    assert PROJECT_INCOMPLETE_MARKER in prompt
    assert "andycraft sync" in prompt
    assert "andycraft doctor" in prompt
