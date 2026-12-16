+++
id = "infrastructure.helm"
title = "Helm"
severity = "user_decision"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Assess whether reusable Kubernetes packaging justifies Helm and version the chart inputs."
rationale = "A change to defaults or values can alter several deployments at once, including upgrades with older overrides."
category = "devops"
tags = ["helm", "infrastructure"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/helm.md"]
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
# Helm

- Introducing Helm requires explicit user approval and a real need for templated/reusable Kubernetes packaging.
- Do not add Helm to a simple Kubernetes deployment solely because it is common.
- Keep values schemas, defaults, secrets boundaries, and upgrade compatibility explicit.
