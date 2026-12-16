+++
id = "messaging.rabbitmq"
title = "RabbitMQ"
severity = "preferred"
scopes = ["messaging"]
version = "1.0.0"
description = "Specify RabbitMQ routing, confirmations, delivery acknowledgments and failure handling."
rationale = "Acknowledging too early can lose work, while repeated rejection without a dead-letter policy can consume worker capacity."
category = "backend"
tags = ["messaging", "rabbitmq"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/messaging/rabbitmq.md"]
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
# RabbitMQ

- When a message broker is actually needed and no existing broker is mandated, prefer RabbitMQ for work queues, routing, RPC-style messaging, and event delivery in this engineering profile.
- Existing broker choices take precedence; do not introduce RabbitMQ merely because this preference exists.
- Define durable topology where needed, ack/nack behavior, prefetch/backpressure, publisher confirms where loss matters, retry/DLQ policy, correlation IDs, and graceful shutdown.
