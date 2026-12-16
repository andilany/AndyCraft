+++
id = "infrastructure.gitops"
title = "GitOps"
severity = "user_decision"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Define reconciliation, ownership and recovery before enabling GitOps deployment automation."
rationale = "An active controller can reverse a manual repair or propagate a configuration mistake across environments."
category = "devops"
tags = ["gitops", "infrastructure"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/gitops.md"]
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
# GitOps

- GitOps introduction is a user decision requiring explicit approval and an operating model for reconciliation, environments, secrets, rollback, and ownership.
- Do not create GitOps repositories/controllers or alter deployment flow automatically.
