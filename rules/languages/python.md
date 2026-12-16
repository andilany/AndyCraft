+++
id = "languages.python"
title = "Python"
severity = "preferred"
scopes = ["python"]
version = "1.0.0"
description = "Choose compatible Python tooling for new projects and preserve existing environments."
rationale = "Changing the interpreter or package manager can invalidate lockfiles, dependency support and CI setup at the same time."
category = "engineering"
tags = ["languages", "python"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/languages/python.md"]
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
# Python

- For greenfield work, prefer the latest stable Python release supported by the selected stable dependencies; avoid prerelease interpreter or dependency versions by default.
- For greenfield dependency management, prefer `uv`.
- Preserve an existing project's Python version and package manager unless the user approves a migration.
- You may recommend migration from Poetry, pip, or pip-tools to `uv` with concrete benefits, migration cost, and compatibility risks, but never apply that migration without explicit user approval.
- Use modern type syntax and explicit typing; avoid `Any` unless necessary and documented.
