+++
id = "security.oauth2-oidc"
title = "OAuth2 and OIDC"
severity = "conditional"
scopes = ["security"]
version = "1.0.0"
description = "Bind OAuth and OIDC callbacks to the initiating request and validate their destinations."
rationale = "A response sent to the wrong redirect or accepted in a different session can associate the user with the wrong identity."
category = "security"
tags = ["oauth2-oidc", "security"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/security/oauth2-oidc.md"]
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
# OAuth2 / OIDC

- Follow current OAuth2/OIDC security guidance and the chosen provider/library.
- Use Authorization Code + PKCE for browser/public-client flows where applicable; bind and validate `state`, and validate OIDC `nonce` where applicable.
- Validate redirect URIs strictly and do not move authorization codes through extra browser hops without a concrete reason.
