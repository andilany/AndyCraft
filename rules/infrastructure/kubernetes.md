+++
id = "infrastructure.kubernetes"
title = "Kubernetes"
severity = "user_decision"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Justify orchestration needs and specify resources, probes and rollout behavior for Kubernetes."
rationale = "Scheduling and recovery depend on accurate workload settings, and operating a cluster adds ongoing responsibilities."
category = "devops"
tags = ["infrastructure", "kubernetes"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/kubernetes.md"]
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
# Kubernetes

- Introducing Kubernetes is a user decision requiring explicit approval and justification from scaling, availability, deployment, multi-service operations, or platform requirements.
- Never migrate a working Docker/Compose deployment to Kubernetes as a generic maturity upgrade.
- When selected, define resources, probes, security context, disruption, rollout, configuration/secrets, and observability deliberately.
