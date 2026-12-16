+++
id = "data.postgresql"
title = "PostgreSQL"
severity = "preferred"
scopes = ["data"]
version = "1.0.0"
description = "Use relational constraints and transaction semantics to protect PostgreSQL data under concurrency."
rationale = "Concurrent writers can both pass an application-level check before either has committed its change."
category = "backend"
tags = ["data", "postgresql"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/data/postgresql.md"]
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
# PostgreSQL

- Prefer PostgreSQL for greenfield relational domains when no database has already been selected.
- Never migrate an existing MongoDB or other store to PostgreSQL solely because PostgreSQL is preferred.
- Design constraints, indexes, transactions, isolation, and concurrency at the database level where correctness depends on them.
