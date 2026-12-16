+++
id = "frontend.typescript"
title = "TypeScript"
severity = "preferred"
scopes = ["frontend"]
version = "1.0.0"
description = "Model frontend API and domain values explicitly when using TypeScript."
rationale = "An unchecked payload type can hide a changed response shape until a user opens the affected view."
category = "frontend"
tags = ["frontend", "typescript"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/frontend/typescript.md"]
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
# TypeScript

- For greenfield frontend work, prefer TypeScript with strict typing.
- Preserve an existing JavaScript/other frontend stack unless the user approves migration.
- Keep API/domain types explicit and avoid `any` as a default escape hatch.
