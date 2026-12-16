+++
id = "frontend.tailwind"
title = "Tailwind CSS"
severity = "preferred"
scopes = ["frontend"]
version = "1.0.0"
description = "Apply the existing styling system and shared tokens before adding another CSS approach."
rationale = "Parallel spacing and color conventions make the same design change harder to apply consistently across views."
category = "frontend"
tags = ["frontend", "tailwind"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/frontend/tailwind.md"]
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
# Tailwind CSS

- Prefer Tailwind CSS for greenfield styling in this frontend profile.
- Reuse existing design tokens/components and do not introduce Tailwind into an established alternative styling system without approval.
