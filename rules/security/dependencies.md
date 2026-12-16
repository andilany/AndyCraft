+++
id = "security.dependencies"
title = "Dependency Security"
severity = "required"
scopes = ["security"]
version = "1.0.0"
description = "Check compatibility and security implications before changing dependencies."
rationale = "An unrelated upgrade can change transitive requirements and make the cause of a regression harder to isolate."
category = "security"
tags = ["dependencies", "security"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/security/dependencies.md"]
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
# Dependency Security

- Prefer current stable compatible dependencies; avoid prerelease versions unless the project explicitly accepts an exception.
- Check current documentation/release constraints before installing, upgrading, or integrating fast-moving libraries.
- Do not perform bulk dependency upgrades unrelated to the task.
- Security fixes should preserve compatibility where possible and be verified by tests/scans.
