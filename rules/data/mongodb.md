+++
id = "data.mongodb"
title = "MongoDB"
severity = "optional"
scopes = ["data"]
version = "1.0.0"
description = "Fit document storage to access patterns and define who owns the data before adding another store."
rationale = "Two databases with overlapping responsibilities complicate consistency, backup and recovery."
category = "backend"
tags = ["data", "mongodb"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/data/mongodb.md"]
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
# MongoDB

- Use MongoDB when the domain and query/access patterns genuinely benefit from document storage.
- Do not introduce MongoDB next to PostgreSQL without a concrete ownership boundary and operational reason.
- Preserve an existing MongoDB design unless the user approves migration.
