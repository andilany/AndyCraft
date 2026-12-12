+++
id = "ml.evaluations"
title = "AI Evaluations"
severity = "conditional"
scopes = ["ml"]
+++
# AI Evaluations

- Before changing a model, prompt, retrieval strategy or tool contract, define success criteria and compare against a recorded baseline using the same representative cases.
- Include permission denials, ambiguous requests, untrusted instructions and tool failures. Check actual side effects as well as the final answer.
- Use deterministic checks for schemas, permissions and tool arguments. For variable outputs, apply a reviewed rubric and repeat runs where variance could change the decision.
- Version sanitized evaluation cases with the model and prompt configuration. Report regressions, latency and cost, and keep a rollback path for changes to production behavior.
