+++
id = "infrastructure.healthchecks"
title = "Health Checks"
severity = "conditional"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Distinguish startup, liveness and readiness signals for the deployed runtime."
rationale = "Restarting healthy processes during a downstream outage can turn a temporary loss of readiness into a restart loop."
category = "devops"
tags = ["healthchecks", "infrastructure"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/healthchecks.md"]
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
# Health Checks

- Implement liveness/readiness/startup checks when the runtime/orchestrator uses them.
- Liveness should detect unrecoverable process state; readiness should reflect ability to serve traffic without causing restart loops for downstream outages.
- Keep health endpoints lightweight and avoid exposing secrets/internal diagnostics publicly.
