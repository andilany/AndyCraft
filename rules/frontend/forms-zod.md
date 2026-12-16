+++
id = "frontend.forms-zod"
title = "React Hook Form and Zod"
severity = "preferred"
scopes = ["frontend"]
version = "1.0.0"
description = "Use schema-based feedback for complex forms and keep authoritative validation on the server."
rationale = "A browser can report mistakes early, but a caller can submit a request without going through the form."
category = "frontend"
tags = ["forms-zod", "frontend"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/frontend/forms-zod.md"]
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
# Forms and Zod

- Prefer React Hook Form + Zod for non-trivial greenfield forms and client validation.
- Client validation improves UX but never replaces server-side validation.
