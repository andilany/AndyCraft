+++
id = "architecture.microservices"
title = "Microservices"
severity = "user_decision"
scopes = ["architecture"]
version = "1.0.0"
description = "Evaluate service boundaries against scaling, deployment and ownership needs."
rationale = "Splitting a process creates network failure modes and additional deployments that a small team must maintain."
category = "engineering"
tags = ["architecture", "microservices"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/architecture/microservices.md"]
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
# Microservices

- Do not introduce or remove microservices without explicit user approval.
- Recommend microservices only when concrete boundaries, independent scaling/deployment, failure isolation, ownership, or workload separation justify the operational cost.
- A monolith or modular monolith is not considered inferior by default.
