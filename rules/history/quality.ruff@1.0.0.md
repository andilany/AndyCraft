+++
id = "quality.ruff"
title = "Ruff"
severity = "required"
scopes = ["python", "quality"]
version = "1.0.0"
description = "Python projects in this profile must use Ruff for linting/format consistency."
rationale = "A reproducible project check catches regressions and makes review decisions auditable."
category = "engineering"
tags = ["python", "quality", "ruff"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/quality/ruff.md"]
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
# Ruff

- Python projects in this profile must use Ruff for linting/format consistency.
- Fix the underlying issue rather than disabling rules globally; targeted ignores require a concrete reason.
- Preserve an existing Ruff configuration unless a requested change requires updating it.
