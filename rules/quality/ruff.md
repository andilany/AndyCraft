+++
id = "quality.ruff"
title = "Ruff"
severity = "preferred"
scopes = ["python", "quality"]
version = "1.1.0"
description = "Run the repository's configured Ruff checks and keep any ignores narrowly scoped."
rationale = "Changing project-wide lint settings to resolve one warning changes the checks applied to unrelated code."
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

- If the project uses Ruff, run its configured checks on the affected code. Preserve its settings and justify targeted ignores. Respect an existing alternative.
