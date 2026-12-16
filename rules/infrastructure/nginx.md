+++
id = "infrastructure.nginx"
title = "Nginx"
severity = "conditional"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Preserve working Nginx routing and assess required features before changing proxy software."
rationale = "Existing directives can encode forwarding and performance assumptions that a replacement proxy would need to reproduce."
category = "devops"
tags = ["infrastructure", "nginx"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/nginx.md"]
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
# Nginx

- Use Nginx when the existing project already relies on it or its feature/performance/configuration needs justify it.
- Do not replace working Nginx with Caddy without explicit user approval.
