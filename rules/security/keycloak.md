+++
id = "security.keycloak"
title = "Keycloak"
severity = "preferred"
scopes = ["security"]
version = "1.0.0"
description = "Preserve the chosen identity provider and make approved Keycloak configuration reproducible."
rationale = "Drift between realm and client settings can break sign-in or grant different permissions across environments."
category = "security"
tags = ["keycloak", "security"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/security/keycloak.md"]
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
# Keycloak

- For greenfield centralized identity in this profile, prefer Keycloak when it fits deployment and operations.
- Existing identity providers take precedence; migration to Keycloak requires explicit user approval.
- Keep realm/client configuration reproducible and avoid embedding administrative credentials in application code.
