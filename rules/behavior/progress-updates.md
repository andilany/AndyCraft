+++
id = "behavior.progress-updates"
title = "Progress Updates"
severity = "optional"
scopes = ["all"]
version = "1.0.0"
description = "Use for long interactive tasks where the user cannot see progress."
rationale = "Codex already suggests a cadence. Use only with a visible progress channel. Skip unchanged waits and check older Codex model guidance before enabling."
category = "agent-behavior"
tags = ["astra", "behavior", "gpt-6.3-astra", "progress-updates"]
sources = ["https://developers.openai.com/api/docs/guides/latest-model", "https://developers.openai.com/cookbook/examples/gpt-5/codex_prompting_guide"]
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
# Progress Updates

- During long-running tasks, provide concise progress updates approximately {progress_seconds} seconds apart when meaningful, then continue working.
