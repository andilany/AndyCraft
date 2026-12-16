+++
id = "quality.bandit"
title = "Bandit"
severity = "preferred"
scopes = ["python", "quality", "security"]
version = "1.1.0"
description = "Review findings from configured Python security checks and justify targeted exclusions."
rationale = "A broad exclusion can hide a new unsafe call next to a previously reviewed false positive."
category = "security"
tags = ["bandit", "python", "quality", "security"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/quality/bandit.md"]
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
# Bandit

- Use the configured Python security checks, such as Bandit. Review findings and justify narrow exclusions. Ask before adding a new tool.
