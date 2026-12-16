+++
id = "ml.service-boundaries"
title = "ML Service Boundaries"
severity = "conditional"
scopes = ["ml"]
version = "1.0.0"
description = "Make model inputs, outputs and resource ownership explicit within the selected service architecture."
rationale = "Unclear ownership can lead two components to load the same model or disagree about who releases a device allocation."
category = "engineering"
tags = ["ml", "service-boundaries"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/ml/service-boundaries.md"]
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
# ML Service Boundaries

- Keep ML/GPU services independently understandable with explicit input/output contracts and resource ownership.
- Gateway, orchestration, IO/DB, and model-service separation is appropriate when the project has chosen those boundaries; never split or merge services without user approval.
