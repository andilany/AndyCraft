+++
id = "architecture.orchestration"
title = "Orchestration"
severity = "user_decision"
scopes = ["architecture"]
version = "1.0.0"
description = "Evaluate when a workflow needs a coordinator for state, deadlines and approvals."
rationale = "A central coordinator can expose pending work and recovery decisions, but changing coordination also changes how participants handle failures."
category = "engineering"
tags = ["architecture", "orchestration"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/architecture/orchestration.md"]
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
# Orchestration

- Choosing orchestration versus choreography is a user architecture decision.
- The agent may recommend orchestration when explicit workflow state, SLAs, retries, compensation, visibility, or human approval require central coordination, but must not migrate the project without approval.
