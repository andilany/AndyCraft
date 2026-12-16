+++
id = "core.documentation"
title = "Documentation"
severity = "preferred"
scopes = ["all"]
version = "1.0.0"
description = "Keep examples and operating instructions aligned with externally visible changes."
rationale = "A stale command or setup step can prevent users from reproducing a working installation."
category = "documentation"
tags = ["core", "documentation"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/core/documentation.md"]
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
# Documentation

- Update documentation when public behavior, contracts, architecture decisions, operations, setup, or user-facing workflows materially change.
- Do not create documentation churn for internal changes that leave documented behavior unchanged.
- Keep examples synchronized with the actual supported interface.
