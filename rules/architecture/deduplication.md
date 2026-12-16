+++
id = "architecture.deduplication"
title = "Deduplication"
severity = "conditional"
scopes = ["architecture"]
version = "1.0.0"
description = "Recognize redelivered events by durable identifiers across concurrent consumers."
rationale = "Two workers can process the same message before either records its completion, and delayed retries can outlive a short retention window."
category = "engineering"
tags = ["architecture", "deduplication"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/architecture/deduplication.md"]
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
# Deduplication

- For at-least-once delivery, design durable deduplication using stable message/event identifiers and appropriate retention.
- Make deduplication concurrency-safe and observable.
