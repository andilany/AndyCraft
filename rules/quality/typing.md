+++
id = "quality.typing"
title = "Typing"
severity = "required"
scopes = ["python", "quality"]
version = "1.0.0"
description = "Express Python interface contracts precisely and isolate unavoidable dynamic values."
rationale = "A value typed as Any can let an incompatible value pass through several typed callers without a diagnostic."
category = "engineering"
tags = ["python", "quality", "typing"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/quality/typing.md"]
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
# Typing

- Public and non-trivial Python code should have useful parameter and return annotations.
- Prefer precise types and protocols over `Any`; document unavoidable dynamic boundaries.
- Keep type checking compatible with the project's configured checker and strictness.
- Do not add broad type ignores to silence a local problem.
