+++
id = "architecture.idempotency"
title = "Idempotency"
severity = "required"
scopes = ["architecture", "backend"]
version = "1.0.0"
description = "Protect state changes against duplicate requests and concurrent retries."
rationale = "A lost response can trigger a second request after the first transaction has already committed."
category = "engineering"
tags = ["architecture", "backend", "idempotency"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/architecture/idempotency.md"]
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
# Idempotency

- Externally retried or distributed state-changing operations must be safe against duplicate delivery when duplicates are possible.
- Prefer durable idempotency keys, uniqueness constraints, transactional state transitions, or equivalent guarantees at the correct boundary.
- Do not rely only on an in-memory pre-check for correctness under concurrency.
