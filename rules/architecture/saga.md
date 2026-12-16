+++
id = "architecture.saga"
title = "Saga"
severity = "conditional"
scopes = ["architecture"]
version = "1.0.0"
description = "Plan compensating actions for business operations spanning independent commits."
rationale = "A local rollback cannot undo a step another service has already committed, and the compensation itself can fail."
category = "engineering"
tags = ["architecture", "saga"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/architecture/saga.md"]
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
# Saga

- Use Saga only for distributed business transactions that actually require compensation across independently committed steps.
- Make compensation, idempotency, failure states, and observability explicit.
- Introducing Saga where a local database transaction is sufficient requires user approval because it increases complexity.
