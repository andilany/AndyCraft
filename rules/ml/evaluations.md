+++
id = "ml.evaluations"
title = "AI Evaluations"
severity = "conditional"
scopes = ["ml"]
version = "1.0.0"
description = "Compare model and prompt changes on versioned cases with consistent checks for outcomes, costs and side effects."
rationale = "An improved final response can conceal a permission violation, a slower tool call or a regression on a different case."
category = "testing"
tags = ["evaluations", "ml"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/ml/evaluations.md"]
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
# AI Evaluations

- Before changing a model, prompt, retrieval strategy or tool contract, define success criteria and compare against a recorded baseline using the same representative cases.
- Include permission denials, ambiguous requests, untrusted instructions and tool failures. Check actual side effects as well as the final answer.
- Use deterministic checks for schemas, permissions and tool arguments. For variable outputs, apply a reviewed rubric and repeat runs where variance could change the decision.
- Version sanitized evaluation cases with the model and prompt configuration. Report regressions, latency and cost, and keep a rollback path for changes to production behavior.
