+++
id = "data.django-migrations"
title = "Django Migrations"
severity = "conditional"
scopes = ["python", "django", "data"]
version = "1.0.0"
description = "Plan Django migrations around table size, locks, backfills and deployment order."
rationale = "Adding a required field in one step can block writers or leave older application instances unable to insert rows."
category = "backend"
tags = ["data", "django", "django-migrations", "python"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/data/django-migrations.md"]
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
# Django Migrations

- Django model/schema changes require Django migrations.
- Review data migrations and deployment ordering for large tables, locks, defaults, backfills, and mixed-version operation.
