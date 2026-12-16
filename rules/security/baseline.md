+++
id = "security.baseline"
title = "Security Baseline"
severity = "required"
scopes = ["security"]
version = "1.0.0"
description = "Apply least privilege and validate data and permissions at each trust boundary."
rationale = "Client-side checks can be bypassed, so the component controlling access must enforce the policy itself."
category = "security"
tags = ["baseline", "security"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/security/baseline.md"]
source_type = "project"
evidence_level = "project_policy"
supported_harnesses = ["*"]
supported_models = ["*"]
activation = "always"
conflicts = []
dependencies = []
supersedes = []
native_behavior = []
status = "active"
last_verified_at = "2026-12-12"
review_after = "2027-06-12"
+++
# Security Baseline

- Validate untrusted input at trust boundaries and use least privilege.
- Keep authentication and authorization enforcement server-side and deny by default where access is not explicitly granted.
- Use parameterized database access, safe output encoding, secure transport, and dependency/security scanning appropriate to the project.
- Never weaken a security control merely to make tests or local development pass.
