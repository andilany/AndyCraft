+++
id = "data.redis"
title = "Redis"
severity = "conditional"
scopes = ["data"]
version = "1.0.0"
description = "Define expiry, eviction and recovery expectations for each Redis use case."
rationale = "An evicted key may be cheap to recompute in a cache yet represent lost business data in a persistent workflow."
category = "backend"
tags = ["data", "redis"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/data/redis.md"]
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
# Redis

- Use Redis for caching, ephemeral coordination, rate limiting, short-lived state, or selected queue/backplane use cases when those requirements exist.
- Do not treat Redis as a durable source of truth unless persistence and failure semantics were explicitly designed.
- Set TTLs, key namespaces, memory policy, serialization, and stampede protection deliberately.
