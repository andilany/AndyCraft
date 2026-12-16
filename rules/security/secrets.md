+++
id = "security.secrets"
title = "Secrets"
severity = "required"
scopes = ["security"]
version = "1.0.0"
description = "Keep credentials out of code, logs and examples and invalidate exposed values."
rationale = "Removing a value from the current file leaves any earlier copies in history, logs or caches usable until revocation."
category = "security"
tags = ["secrets", "security"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/security/secrets.md"]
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
# Secrets

- Never commit, print, log, expose, or copy secrets, passwords, API keys, private keys, refresh tokens, or sensitive `.env` values.
- Use the project's configuration/secret-management abstraction and provide only safe example placeholders in documentation.
- Rotate or invalidate exposed credentials rather than merely deleting them from the latest source tree.
