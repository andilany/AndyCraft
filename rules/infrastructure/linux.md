+++
id = "infrastructure.linux"
title = "Linux"
severity = "preferred"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Check backend runtime assumptions against Linux and the supported development platforms."
rationale = "File permissions, path handling and shutdown signals can behave differently on a developer machine and a production host."
category = "devops"
tags = ["infrastructure", "linux"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/linux.md"]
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
# Linux

- Prefer Linux as the production/runtime baseline for backend services unless deployment requirements specify otherwise.
- Use portable paths, signals, permissions, services, and filesystem semantics where cross-platform development matters.
