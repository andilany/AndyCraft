+++
id = "architecture.retry-backoff"
title = "Retry and Backoff"
severity = "conditional"
scopes = ["architecture"]
version = "1.0.0"
description = "Limit retries to transient failures and space attempts to protect the recovering service."
rationale = "Simultaneous retries can recreate overload, while repeating a permanent failure wastes time and capacity."
category = "engineering"
tags = ["architecture", "retry-backoff"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/architecture/retry-backoff.md"]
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
# Retry and Backoff

- Retry only transient failures and use bounded attempts with backoff and jitter where appropriate.
- Preserve idempotency before retrying side effects.
- Do not retry validation, authorization, or permanent business failures.
