+++
id = "backend.pydantic"
title = "Pydantic"
severity = "conditional"
scopes = ["python", "backend"]
version = "1.0.0"
description = "Define explicit validation and serialization schemas at FastAPI boundaries."
rationale = "Persistence models often include internal fields or accept values that should never appear in a public API."
category = "backend"
tags = ["backend", "pydantic", "python"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/backend/pydantic.md"]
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
# Pydantic

- In FastAPI projects, prefer Pydantic for API validation and serialization unless the project already standardizes another contract layer.
- Keep boundary schemas separate from persistence models when their lifecycles differ.
- Use current stable Pydantic APIs and explicit validation rules.
