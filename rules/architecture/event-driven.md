+++
id = "architecture.event-driven"
title = "Event-Driven Architecture"
severity = "user_decision"
scopes = ["architecture"]
version = "1.0.0"
description = "Define ownership, schema evolution, ordering and recovery for approved event flows."
rationale = "Producers and consumers can deploy independently, so an older event may reach a newer handler during replay."
category = "engineering"
tags = ["architecture", "event-driven"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/architecture/event-driven.md"]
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
# Event-Driven Architecture

- Event-driven architecture is a user decision; never introduce it or convert synchronous flows to events without explicit approval.
- When it is selected or already exists, define event ownership, schemas, idempotency, ordering assumptions, retries, dead-letter behavior, observability, and replay strategy.
