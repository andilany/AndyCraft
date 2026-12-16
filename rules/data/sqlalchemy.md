+++
id = "data.sqlalchemy"
title = "SQLAlchemy"
severity = "conditional"
scopes = ["python", "data"]
version = "1.0.0"
description = "Define SQLAlchemy session and transaction ownership and parameterize any direct SQL."
rationale = "A shared session can mix changes from concurrent requests, allowing one rollback to undo unrelated work."
category = "backend"
tags = ["data", "python", "sqlalchemy"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/data/sqlalchemy.md"]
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
# SQLAlchemy

- For non-Django relational Python projects, prefer current SQLAlchemy 2.x ORM style and async sessions when the driver supports async I/O.
- Keep session/transaction ownership explicit and avoid hidden global sessions.
- Direct SQL is acceptable when justified by performance or database-specific behavior, but it must be parameterized and follow project data-access conventions.
