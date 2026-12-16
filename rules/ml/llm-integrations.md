+++
id = "ml.llm-integrations"
title = "LLM Integrations"
severity = "conditional"
scopes = ["ml"]
version = "1.0.0"
description = "Validate model outputs and control failure handling, usage limits and authorization at the application boundary."
rationale = "A streamed response may end early or contain invalid values even when the provider accepted the request."
category = "model-adaptation"
tags = ["llm-integrations", "ml"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/ml/llm-integrations.md"]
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
# LLM Integrations

- Keep provider, model identifier and prompt version in configuration. Verify required capabilities before changing models or selecting a fallback.
- Prefer versioned output schemas. Validate shape, bounds and business constraints before using model output, including after a streamed response completes.
- Handle refusals, truncation, timeouts and rate limits explicitly. Bound retries, context size and cost, and propagate cancellation.
- Track the model, latency, usage and failure modes without recording sensitive prompts or responses by default.
- Enforce application authorization and required approvals before model output can trigger privileged actions.
