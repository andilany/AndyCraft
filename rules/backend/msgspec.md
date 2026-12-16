+++
id = "backend.msgspec"
title = "msgspec"
severity = "conditional"
scopes = ["python", "backend", "django"]
version = "1.0.0"
description = "Evaluate msgspec for serialization where it fits the chosen Django API stack."
rationale = "A second serializer can change field handling and validation errors while adding maintenance work for the same wire contract."
category = "backend"
tags = ["backend", "django", "msgspec", "python"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/backend/msgspec.md"]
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
# msgspec

- Prefer `msgspec` for serialization/contracts in the selected django-modern-rest stack.
- Do not introduce it into an existing project that already has a stable serialization layer unless there is a measured benefit and user approval.
