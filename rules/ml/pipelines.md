+++
id = "ml.pipelines"
title = "ML Pipelines"
severity = "conditional"
scopes = ["ml"]
version = "1.0.0"
description = "Define stage contracts, provenance and durable recovery points for model pipelines."
rationale = "After a partial failure, workers need to know which inputs produced each artifact and which steps can safely run again."
category = "engineering"
tags = ["ml", "pipelines"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/ml/pipelines.md"]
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
# ML Pipelines

- Model pipeline stages with explicit contracts, status, retryability, provenance, and observability.
- Persist workflow state when restart/retry semantics require durability.
- Orchestration technology and service boundaries remain project/user architecture decisions.
