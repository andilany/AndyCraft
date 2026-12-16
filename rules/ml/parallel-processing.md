+++
id = "ml.parallel-processing"
title = "ML Parallel Processing"
severity = "conditional"
scopes = ["ml"]
version = "1.0.0"
description = "Size concurrent work to the available CPU, GPU, memory and downstream capacity."
rationale = "Scheduling every item at once can exhaust memory or overload a dependency before the first results are consumed."
category = "engineering"
tags = ["ml", "parallel-processing"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/ml/parallel-processing.md"]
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
# Parallel Processing

- Separate async I/O concurrency from CPU/GPU parallelism.
- Bound concurrency according to VRAM, RAM, CPU, downstream rate limits, and queue capacity.
- Avoid unbounded `gather`/task creation for large datasets.
