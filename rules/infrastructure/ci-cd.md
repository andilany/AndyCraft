+++
id = "infrastructure.ci-cd"
title = "CI/CD"
severity = "preferred"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Automate repository checks and preserve control over release and deployment steps."
rationale = "A workflow edit can silently bypass a critical check or publish artifacts under the runner's credentials."
category = "devops"
tags = ["ci-cd", "infrastructure"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/ci-cd.md"]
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
# CI/CD

- Automate repeatable lint, type, security, test, build, and deployment checks appropriate to the repository.
- CI configuration changes must preserve existing release/deployment ownership and never deploy without the user's authorized workflow.
- Fail clearly rather than silently skipping critical checks.
