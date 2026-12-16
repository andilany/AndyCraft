+++
id = "infrastructure.windows"
title = "Windows"
severity = "conditional"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Isolate Windows-specific behavior and test shell and path assumptions in portable tooling."
rationale = "Scripts that depend on GNU utilities or Unix quoting can misinterpret arguments on Windows."
category = "devops"
tags = ["infrastructure", "windows"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/windows.md"]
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
# Windows

- Support Windows development/runtime only where project requirements demand it; avoid assuming GNU-only shell behavior in cross-platform tooling.
- Keep Windows-specific scripts/config isolated and documented.
