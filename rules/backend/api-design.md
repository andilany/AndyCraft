+++
id = "backend.api-design"
title = "API Design"
severity = "preferred"
scopes = ["backend"]
version = "1.0.0"
description = "Preserve request, response and error contracts while keeping domain logic reusable."
rationale = "Clients depend on status codes and error shapes as well as successful responses, so small transport changes can break deployed callers."
category = "backend"
tags = ["api-design", "backend"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/backend/api-design.md"]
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
# API Design

- Preserve existing API contracts unless a change is explicitly requested.
- Validate input at the boundary, use explicit response schemas, stable error contracts, and appropriate status codes.
- Keep transport concerns thin; business logic belongs in reusable application/domain services.
- Design idempotency for externally retried state-changing operations where duplicates are possible.
