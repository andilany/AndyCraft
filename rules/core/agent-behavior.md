+++
id = "core.agent-behavior"
title = "Agent Behavior"
severity = "required"
scopes = ["all"]
version = "1.0.0"
description = "Ground implementation choices in the repository and keep changes focused on the request."
rationale = "Local tests and configuration often reveal compatibility requirements that a generic coding convention misses."
category = "agent-behavior"
tags = ["agent-behavior", "core"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/core/agent-behavior.md"]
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
# Agent Behavior

- Inspect the relevant implementation, tests, configuration, and nearby patterns before non-trivial changes.
- Treat existing project reality as the source of truth; project conventions override generic preferences.
- Prefer the smallest change that fully solves the requested task and reuse existing abstractions before creating new ones.
- Do not perform unrelated refactoring, renaming, formatting, dependency upgrades, or architecture changes.
- State uncertainty and observed constraints instead of inventing project behavior.
