+++
id = "frontend.tanstack-query"
title = "TanStack Query"
severity = "preferred"
scopes = ["frontend"]
version = "1.0.0"
description = "Keep remote data and its invalidation policy in a single server-state cache."
rationale = "A copy of a query result in a separate store can remain stale after a mutation refreshes the original."
category = "frontend"
tags = ["frontend", "tanstack-query"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/frontend/tanstack-query.md"]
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
# TanStack Query

- Prefer TanStack Query for server-state fetching/caching in React when the project needs client-side remote-state management.
- Do not duplicate server state into Zustand/local stores without a concrete reason.
