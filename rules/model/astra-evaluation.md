+++
id = "model.astra-evaluation"
title = "Astra Prompt Evaluation"
severity = "optional"
scopes = ["all"]
version = "1.0.0"
description = "Test a prompt migration to GPT-6.3 Astra."
rationale = "A vendor suggestion is a hypothesis. Preserve required formats and compare behavior before removing a convention."
category = "model-adaptation"
tags = ["astra", "astra-evaluation", "gpt-6.3-astra", "model"]
sources = ["https://developers.openai.com/api/docs/guides/latest-model"]
source_type = "official"
evidence_level = "vendor"
supported_harnesses = ["*"]
supported_models = ["gpt-6.3-astra", "gpt-6.3-astra-*"]
activation = "opt_in"
conflicts = []
dependencies = []
supersedes = []
native_behavior = []
status = "active"
last_verified_at = "2026-12-12"
review_after = "2027-03-12"
+++
# Astra Prompt Evaluation

- When tuning an Astra prompt, change one broad preference at a time and compare identical cases at the production reasoning setting.
