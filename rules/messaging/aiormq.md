+++
id = "messaging.aiormq"
title = "aiormq"
severity = "conditional"
scopes = ["python", "messaging"]
version = "1.0.0"
description = "Use lower-level AMQP control only where the existing client cannot express the required behavior."
rationale = "Replacing a higher-level client shifts channel recovery and protocol details into application code."
category = "backend"
tags = ["aiormq", "messaging", "python"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/messaging/aiormq.md"]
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
# aiormq

- Use `aiormq` when lower-level AMQP control is required or the existing project already relies on it.
- Do not replace a working aio-pika abstraction with aiormq without a specific need and approval.
