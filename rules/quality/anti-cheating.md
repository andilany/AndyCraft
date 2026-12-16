+++
id = "quality.anti-cheating"
title = "Quality Gate Integrity"
severity = "required"
scopes = ["quality"]
version = "1.0.0"
description = "Preserve the checks that reveal defects and require a reason for narrow exceptions."
rationale = "A passing build loses its value if a patch suppresses the signal that would expose the regression."
category = "testing"
tags = ["anti-cheating", "quality"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/quality/anti-cheating.md"]
source_type = "project"
evidence_level = "project_policy"
supported_harnesses = ["*"]
supported_models = ["*"]
activation = "always"
conflicts = []
dependencies = []
supersedes = []
native_behavior = []
status = "active"
last_verified_at = "2026-12-12"
review_after = "2027-06-12"
+++
# Quality Gate Integrity

- Never delete or skip a failing test solely to make CI green.
- Never weaken an assertion, security check, type configuration, lint rule, or error handling merely to satisfy a tool.
- Never mock the behavior under test, hard-code test outputs into production code, or claim verification that was not executed.
- Broad `noqa`, `type: ignore`, disabled linting, or swallowed exceptions require an explicit technical reason.
