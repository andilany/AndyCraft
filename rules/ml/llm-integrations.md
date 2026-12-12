+++
id = "ml.llm-integrations"
title = "LLM Integrations"
severity = "conditional"
scopes = ["ml"]
+++
# LLM Integrations

- Keep provider, model identifier and prompt version in configuration. Verify required capabilities before changing models or selecting a fallback.
- Prefer versioned output schemas. Validate shape, bounds and business constraints before using model output, including after a streamed response completes.
- Handle refusals, truncation, timeouts and rate limits explicitly. Bound retries, context size and cost, and propagate cancellation.
- Track the model, latency, usage and failure modes without recording sensitive prompts or responses by default.
- Enforce application authorization and required approvals before model output can trigger privileged actions.
