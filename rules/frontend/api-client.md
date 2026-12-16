+++
id = "frontend.api-client"
title = "Frontend API Client"
severity = "conditional"
scopes = ["frontend"]
version = "1.0.0"
description = "Align browser requests, error handling and authentication retries with the existing HTTP client."
rationale = "When two clients each refresh credentials and replay failed requests, a single rejection can start a retry loop."
category = "frontend"
tags = ["api-client", "frontend"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/frontend/api-client.md"]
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
# REST / WebSocket Client

- Use the project's existing Axios or Fetch convention; do not introduce both without need.
- Use REST for request/response APIs and WebSocket only when product requirements need live bidirectional/realtime updates.
- Centralize auth/error/retry behavior carefully and avoid infinite refresh/retry loops.
