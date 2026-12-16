+++
id = "core.external-actions"
title = "External Actions and Git"
severity = "required"
scopes = ["all"]
version = "1.0.0"
description = "Separate permission to edit files from approval to change Git state, publish or deploy."
rationale = "A branch change can disrupt other work, and a push or deployment can affect people outside the current workspace."
category = "git"
tags = ["core", "external-actions"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/core/external-actions.md"]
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
# External Actions and Git

- Read-only Git inspection is allowed unless the user forbids it.
- Never create or switch branches, stage files, commit, push, merge, rebase, create pull requests, create repositories, create tags/releases, rewrite history, reset, clean, deploy, or mutate infrastructure without explicit user approval for that action.
- The user owns commits. Authorization to edit files does not authorize commit or push.
- Never perform an irreversible migration merely because a preferred rule recommends a different tool or architecture.
