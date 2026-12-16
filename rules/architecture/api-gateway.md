+++
id = "architecture.api-gateway"
title = "API Gateway"
severity = "user_decision"
scopes = ["architecture"]
version = "1.0.0"
description = "Assess routing and policy needs before changing the API gateway topology."
rationale = "A gateway can centralize access checks, but every request then depends on another service that someone must operate."
category = "engineering"
tags = ["api-gateway", "architecture"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/architecture/api-gateway.md"]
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
# API Gateway

- Introducing, removing, or consolidating an API Gateway is a user architecture decision requiring explicit approval.
- Recommend it only when routing, authentication, policy enforcement, aggregation, observability, or external API stability justify the added hop and operational ownership.
