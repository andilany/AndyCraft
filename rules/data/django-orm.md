+++
id = "data.django-orm"
title = "Django ORM"
severity = "conditional"
scopes = ["python", "django", "data"]
version = "1.0.0"
description = "Preserve Django model and transaction semantics when choosing ORM or SQL access paths."
rationale = "Ad hoc writes can bypass model behavior, and async support varies by database operation and backend."
category = "backend"
tags = ["data", "django", "django-orm", "python"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/data/django-orm.md"]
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
# Django ORM

- Django projects use Django ORM by default unless the existing project deliberately uses another persistence layer.
- Prefer async ORM methods where Django and the database backend provide real async support.
- Avoid bypassing model/transaction invariants with ad-hoc SQL.
