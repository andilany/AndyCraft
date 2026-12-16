+++
id = "harness.shared-instructions"
title = "Shared Instruction Files"
severity = "optional"
scopes = ["all"]
version = "1.0.0"
description = "Review multi-client instruction delivery."
rationale = "Clients differ in path matching, imports and precedence. Repeating the same text can increase context cost."
category = "harness-adaptation"
tags = ["harness", "shared-instructions"]
sources = ["https://agents.md/", "https://docs.grok.com/build/agents-window/rules", "https://antigravity.google/docs/rules/", "https://zed.dev/docs/ai/instructions", "https://docs.github.com/en/copilot/reference/custom-instructions-support"]
source_type = "official"
evidence_level = "vendor"
supported_harnesses = ["*"]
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
# Shared Instruction Files

- Review which shared and client-specific files reach each agent. Keep one copy of each constraint in its effective inputs.
