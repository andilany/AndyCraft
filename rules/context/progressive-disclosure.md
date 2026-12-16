+++
id = "context.progressive-disclosure"
title = "Progressive Disclosure"
severity = "optional"
scopes = ["all"]
version = "1.0.0"
description = "Keep reusable workflows out of startup instructions."
rationale = "Long procedures can displace task evidence. Check actual agent support before referencing a skill."
category = "context-management"
tags = ["context", "progressive-disclosure"]
sources = ["https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra", "https://agents.md/", "https://code.claude.com/docs/en/memory", "https://geminicli.com/docs/cli/gemini-md/"]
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
# Progressive Disclosure

- Keep only durable constraints in startup instructions. Load a task-specific procedure when it applies.
