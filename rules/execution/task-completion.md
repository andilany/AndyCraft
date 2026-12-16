+++
id = "execution.task-completion"
title = "Task Completion"
severity = "optional"
scopes = ["all"]
version = "1.0.0"
description = "Use for premature stops in authorized work."
rationale = "Codex already requests persistence. Test other agents on recoverable failures. Never bypass approvals or safety boundaries."
category = "task-execution"
tags = ["astra", "execution", "gpt-6.3-astra", "task-completion"]
sources = ["https://developers.openai.com/api/docs/guides/latest-model", "https://developers.openai.com/blog/run-long-horizon-tasks-with-codex"]
source_type = "official"
evidence_level = "vendor"
supported_harnesses = ["*"]
supported_models = ["*"]
activation = "opt_in"
conflicts = []
dependencies = []
supersedes = []
native_behavior = ["codex"]
status = "active"
last_verified_at = "2026-12-12"
review_after = "2027-03-12"
+++
# Task Completion

- Persist until the requested outcome is achieved or a genuine blocker is established. Try alternative approaches within the authorized scope, verify results, and report unfinished work. Do not silently substitute deliverables or reduce requirements.
