+++
id = "messaging.celery"
title = "Celery"
severity = "conditional"
scopes = ["python", "messaging"]
version = "1.0.0"
description = "Match Celery task routing, retry limits and worker shutdown to the workload."
rationale = "A worker can stop after a side effect but before completion is recorded, causing the task to run again."
category = "backend"
tags = ["celery", "messaging", "python"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/messaging/celery.md"]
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
# Celery

- Use Celery when the project already uses it or its task semantics, scheduling, ecosystem, and operational model are a good fit.
- Keep tasks idempotent where retries are possible; define retry policy, serialization, time limits, routing, result backend needs, and worker shutdown behavior.
- Do not introduce Celery when a simpler existing async worker model is sufficient.
