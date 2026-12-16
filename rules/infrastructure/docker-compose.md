+++
id = "infrastructure.docker-compose"
title = "Docker Compose"
severity = "conditional"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Use Compose to make multi-service setup repeatable and state which environment it represents."
rationale = "A local stack may depend on host paths and startup assumptions that do not hold in production."
category = "devops"
tags = ["docker-compose", "infrastructure"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/docker-compose.md"]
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
# Docker Compose

- Use Docker Compose for local/multi-service environments when it reduces setup friction.
- Treat Docker → Docker Compose → Kubernetes → Helm → GitOps as increasing complexity, not an automatic migration path.
- Keep local and production assumptions explicit; Compose is not automatically a production orchestrator.
