+++
id = "core.verification"
title = "Verification Honesty"
severity = "required"
scopes = ["all"]
version = "1.0.0"
description = "Report completed checks, failures and gaps with the evidence actually available."
rationale = "A maintainer deciding whether to merge needs to distinguish an observed pass from an untested assumption."
category = "task-execution"
tags = ["core", "verification"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/core/verification.md"]
source_type = "project"
evidence_level = "project_policy"
supported_harnesses = ["*"]
supported_models = ["*"]
activation = "always"
conflicts = []
dependencies = []
supersedes = []
native_behavior = []
status = "active"
last_verified_at = "2026-12-12"
review_after = "2027-06-12"
+++
# Verification Honesty

- Never claim a test, lint, type check, security scan, build, migration, deployment, or command passed unless it was actually executed successfully.
- Report skipped or unavailable verification explicitly.
- If verification fails, preserve the failure signal and fix the underlying issue rather than weakening checks.
- Distinguish observed results from assumptions.
