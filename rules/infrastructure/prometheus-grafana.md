+++
id = "infrastructure.prometheus-grafana"
title = "Prometheus and Grafana"
severity = "conditional"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Choose service indicators and dashboards that expose latency, failures and resource pressure."
rationale = "A process can remain up while its queues grow and users wait longer for work to finish."
category = "devops"
tags = ["infrastructure", "prometheus-grafana"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/prometheus-grafana.md"]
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
# Prometheus / Grafana

- Prefer Prometheus-compatible metrics and Grafana dashboards when the existing monitoring stack supports them.
- Measure latency, errors, saturation, queue depth, retry/failure rates, and domain SLIs relevant to the service.
