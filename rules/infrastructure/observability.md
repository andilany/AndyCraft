+++
id = "infrastructure.observability"
title = "Observability"
severity = "preferred"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Connect logs, metrics and traces to service failures while keeping sensitive data out of telemetry."
rationale = "A request can cross queues and services before it fails, so isolated log entries may hide which operation first went wrong."
category = "devops"
tags = ["infrastructure", "observability"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/observability.md"]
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
# Observability

- Use structured logs, metrics, and traces around important service boundaries, retries, queues, external calls, and failures.
- Include correlation/request/task identifiers without logging secrets or unnecessary personal data.
- Alert on actionable service-level symptoms rather than raw noise.
