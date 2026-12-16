+++
id = "backend.django"
title = "Django"
severity = "preferred"
scopes = ["python", "backend"]
version = "1.0.0"
description = "Check Django middleware, authentication and ORM support before adopting async request paths."
rationale = "A synchronous component in the request chain can require a thread or make an async database call unsafe."
category = "backend"
tags = ["backend", "django", "python"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/backend/django.md"]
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
# Django

- When the user chooses Django for greenfield backend work, use Django's async capabilities wherever they are genuinely supported.
- Existing Django architecture and installed API layer take precedence over generic preferences.
- Keep ORM access, middleware, authentication, and request lifecycle behavior compatible with async execution where possible.
