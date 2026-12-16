+++
id = "behavior.independent-judgment"
title = "Independent Judgment"
severity = "optional"
scopes = ["all"]
version = "1.0.0"
description = "Use when feedback causes unsupported reversals."
rationale = "Codex already describes this behavior. For other harnesses test on misleading feedback. New evidence and user preferences still matter."
category = "agent-behavior"
tags = ["astra", "behavior", "gpt-6.3-astra", "independent-judgment"]
sources = ["https://developers.openai.com/api/docs/guides/latest-model"]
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
# Independent Judgment

- Evaluate feedback against evidence. Defend valid conclusions, investigate uncertainty, and correct demonstrated mistakes.
