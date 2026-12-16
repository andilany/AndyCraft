+++
id = "infrastructure.opentelemetry"
title = "OpenTelemetry"
severity = "conditional"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Propagate trace context across service and messaging boundaries and control attribute cardinality."
rationale = "A missing context link splits one operation into disconnected traces, while unbounded attributes can make collection expensive."
category = "devops"
tags = ["infrastructure", "opentelemetry"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/opentelemetry.md"]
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
# OpenTelemetry

- Prefer OpenTelemetry for portable tracing/metrics instrumentation when distributed observability is needed.
- Propagate context across HTTP and messaging boundaries, sample deliberately, and avoid high-cardinality sensitive attributes.
