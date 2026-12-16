+++
id = "architecture.sla-timers"
title = "SLA Timers"
severity = "conditional"
scopes = ["architecture"]
version = "1.0.0"
description = "Define durable deadlines, cancellation and restart behavior for timed workflows."
rationale = "A process restart can lose a sleeping timer, leaving an overdue action unprocessed or causing it to fire twice."
category = "engineering"
tags = ["architecture", "sla-timers"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/architecture/sla-timers.md"]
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
# SLA Timers

- When business workflows have deadlines, model SLA timers explicitly and durably rather than relying on process-local sleeps.
- Define timezone, retry, restart, missed-deadline, and cancellation semantics.
