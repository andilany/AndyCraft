+++
id = "ml.batching"
title = "ML Batching"
severity = "conditional"
scopes = ["ml"]
version = "1.0.0"
description = "Bound batch size and wait time against measured throughput, memory use and latency requirements."
rationale = "Waiting for a full batch can exceed a request deadline at low traffic, while oversized batches can exhaust device memory."
category = "engineering"
tags = ["batching", "ml"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/ml/batching.md"]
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
# Batching

- Use bounded batching when it measurably improves GPU/CPU throughput without violating latency/SLA constraints.
- Set maximum batch size, wait window, memory budget, backpressure, and partial-failure semantics explicitly.
