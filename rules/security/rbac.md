+++
id = "security.rbac"
title = "RBAC"
severity = "conditional"
scopes = ["security"]
version = "1.0.0"
description = "Define permissions centrally and test allowed and denied operations on the server."
rationale = "A hidden control in the interface does not prevent a caller from sending the corresponding request directly."
category = "security"
tags = ["rbac", "security"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/security/rbac.md"]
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
# RBAC

- Enforce RBAC server-side at the appropriate boundary and deny access not explicitly granted.
- Keep roles/permissions centrally defined and test both allowed and forbidden paths.
- UI hiding is not authorization.
