+++
id = "backend.fastapi"
title = "FastAPI"
severity = "preferred"
scopes = ["python", "backend"]
version = "1.0.0"
description = "Apply FastAPI conventions to new or existing FastAPI services without forcing a framework migration."
rationale = "Thin route handlers leave business behavior independently testable and keep request-specific dependencies at the HTTP boundary."
category = "backend"
tags = ["backend", "fastapi", "python"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/backend/fastapi.md"]
source_type = "project"
evidence_level = "project_policy"
supported_harnesses = ["*"]
supported_models = ["*"]
activation = "selected"
conflicts = []
dependencies = []
supersedes = []
native_behavior = []
status = "active"
last_verified_at = "2026-12-12"
review_after = "2027-06-12"
+++
# FastAPI

- For greenfield Python APIs when no framework was chosen, prefer FastAPI.
- Existing frameworks take precedence; never migrate an established API to FastAPI without user approval.
- Use dependency injection deliberately, keep route handlers thin, and avoid blocking I/O in async endpoints.
- Follow current stable FastAPI APIs and project conventions rather than remembered outdated examples.
