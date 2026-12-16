+++
id = "security.auth"
title = "Authentication"
severity = "required"
scopes = ["security"]
version = "1.0.0"
description = "Use maintained authentication libraries and separate session handling from authorization decisions."
rationale = "A valid login alone says nothing about permission to access a resource, and exposed browser credentials can outlive a session."
category = "security"
tags = ["auth", "security"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/security/auth.md"]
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
# Authentication

- Prefer maintained authentication/OIDC libraries over hand-rolled protocol implementations.
- Do not store long-lived refresh credentials in JavaScript-readable `localStorage` as the default browser architecture; prefer safer session/BFF or HttpOnly cookie designs when appropriate.
- Separate authentication from authorization and validate token purpose and session lifecycle explicitly.
- Never invent cryptographic protocols or custom token formats for convenience.
