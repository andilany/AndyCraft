+++
id = "backend.django-modern-rest"
title = "django-modern-rest"
severity = "preferred"
scopes = ["python", "backend", "django"]
version = "1.1.0"
description = "Verify release maturity and compatibility before using django-modern-rest in a selected Django stack."
rationale = "A prerelease API can change quickly, and replacing an existing REST layer can affect every endpoint using its conventions."
category = "backend"
tags = ["backend", "django", "django-modern-rest", "python"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/backend/django-modern-rest.md"]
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
# django-modern-rest

- For new Django API work, prefer `django-modern-rest` together with `msgspec` when the user has selected this stack.
- `django-modern-rest` requires an explicit exception before choosing an Alpha or other prerelease. Verify the actual release status first.
- Do not migrate an established DRF or other API layer to django-modern-rest without explicit user approval.
- Re-check its current API and compatibility before installation or upgrades.
