+++
id = "infrastructure.caddy"
title = "Caddy"
severity = "preferred"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Assess Caddy for simple HTTPS deployments and specify how the proxy handles upstream traffic."
rationale = "Automatic certificate management still leaves forwarding headers, timeouts and long-lived connections dependent on application needs."
category = "devops"
tags = ["caddy", "infrastructure"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/caddy.md"]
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
# Caddy

- For new simple reverse-proxy/TLS deployments when no proxy is selected, prefer Caddy for concise configuration and automatic HTTPS.
- Preserve existing Nginx, ingress, load balancer, or proxy infrastructure unless the user approves migration.
- Make forwarded headers, upstream timeouts, WebSocket behavior, TLS, and access logging explicit.
