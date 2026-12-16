+++
id = "data.alembic"
title = "Alembic"
severity = "conditional"
scopes = ["python", "data"]
version = "1.0.0"
description = "Review schema and data migration steps for SQLAlchemy deployments with overlapping versions."
rationale = "A generated schema diff cannot infer how to backfill existing rows or keep an older application version working."
category = "backend"
tags = ["alembic", "data", "python"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/data/alembic.md"]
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
# Alembic

- SQLAlchemy schema changes require an Alembic migration unless the project has an established equivalent.
- Review generated migrations; do not assume autogenerate captures data migration, constraint, enum, index, or downgrade semantics correctly.
- Prefer backward-compatible rollout when deployments can overlap versions.
