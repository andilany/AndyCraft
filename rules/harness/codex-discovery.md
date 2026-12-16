+++
id = "harness.codex-discovery"
title = "Codex Instruction Discovery"
severity = "optional"
scopes = ["all"]
version = "1.0.0"
description = "Diagnose missing repository instructions in Codex."
rationale = "A nearer override or the combined project document limit can hide intended guidance."
category = "harness-adaptation"
tags = ["codex-discovery", "harness"]
sources = ["https://learn.chatgpt.com/docs/agent-configuration/agents-md"]
source_type = "official"
evidence_level = "vendor"
supported_harnesses = ["codex"]
supported_models = ["*"]
activation = "opt_in"
conflicts = []
dependencies = []
supersedes = []
native_behavior = []
status = "active"
last_verified_at = "2026-12-12"
review_after = "2027-03-12"
+++
# Codex Instruction Discovery

- Check the working directory, AGENTS.override.md and the configured project document byte limit before duplicating a missing instruction.
