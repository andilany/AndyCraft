+++
id = "security.jwt"
title = "JWT"
severity = "conditional"
scopes = ["security"]
version = "1.0.0"
description = "Validate JWT integrity, intended recipient, lifetime and token purpose before granting access."
rationale = "A correctly signed token may belong to another service or identify a user without authorizing the requested operation."
category = "security"
tags = ["jwt", "security"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/security/jwt.md"]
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
# JWT

- Validate signature, allowed algorithms, issuer, audience, expiry, not-before where used, and token purpose/type.
- Access, refresh, and ID tokens are not interchangeable.
- Prefer short-lived access tokens and replay-aware refresh/session handling; avoid logging raw tokens.
