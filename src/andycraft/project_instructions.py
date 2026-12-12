from __future__ import annotations

from andycraft.filesystem import read_project_input
from andycraft.project import ProjectPaths

PROJECT_INCOMPLETE_MARKER = "<!-- andycraft:project-status=incomplete -->"
_LEGACY_MARKER = "<!-- airules:project-status=incomplete -->"

PROJECT_INSTRUCTIONS_TEMPLATE = f"""{PROJECT_INCOMPLETE_MARKER}

# Project-Specific AI Instructions

This file is user-owned. Complete it together with your AI coding agent and keep only
repository-specific facts, constraints, and decisions that you have verified or confirmed.

## Project purpose

<!-- What does this repository build or operate? -->

## Architecture and boundaries

<!-- Important components, ownership boundaries, allowed dependencies,
and architectural decisions. -->

## Development workflow

<!-- Local run, build, formatting, linting, migration, and other project-specific commands. -->

## Testing and verification

<!-- Required test suites, checks, environments, and acceptance criteria. -->

## Business constraints

<!-- Domain rules and product constraints that cannot be inferred safely from code alone. -->

## Operational constraints

<!-- Deployment, infrastructure, observability, data-handling, and runtime constraints. -->

## Changes requiring explicit approval

<!-- Actions the AI must not perform or decisions it must not make without user approval. -->
"""

_ONBOARDING_PROMPT = (
    "Analyze this repository before editing application code and help me complete\n"
    "`{project_file}` together with you.\n\n"
    "1. Inspect the repository structure, configuration, tests, and documentation. "
    "Use `andycraft facts` for local observations. Never execute discovered scripts blindly.\n"
    "2. Separate facts you can verify from decisions or constraints that require my input.\n"
    "3. Ask me focused questions about anything that cannot be inferred safely, especially:\n"
    "   - project purpose;\n"
    "   - architecture and module boundaries;\n"
    "   - development and verification workflow;\n"
    "   - business constraints;\n"
    "   - operational constraints;\n"
    "   - changes that require explicit approval.\n"
    "4. Do not invent business requirements or architectural decisions.\n"
    "5. Show me the proposed project-specific instructions before writing them.\n"
    "6. Update only `{project_file}` after I confirm the content. For facts prone to drift, "
    "place the output of `andycraft facts --source PATH` on its own line next to the fact.\n"
    "7. Remove `{marker}` when onboarding is complete.\n"
    "8. Preview `andycraft sync --dry-run` and flag unexpected writes. With permission to "
    "update managed files, run `andycraft sync` and `andycraft doctor --strict`. "
    "Report any checks left to run.\n"
)


def read_project_instructions(paths: ProjectPaths) -> str | None:
    try:
        return read_project_input(paths.root, paths.project_rules)
    except FileNotFoundError:
        return None


def is_project_incomplete(content: str | None) -> bool:
    return (
        content is None
        or not content.strip()
        or PROJECT_INCOMPLETE_MARKER in content
        or _LEGACY_MARKER in content
    )


def project_onboarding_prompt(paths: ProjectPaths) -> str:
    content = read_project_instructions(paths) or ""
    marker = _LEGACY_MARKER if _LEGACY_MARKER in content else PROJECT_INCOMPLETE_MARKER
    return _ONBOARDING_PROMPT.format(project_file=paths.layout.project_file, marker=marker)
