+++
id = "messaging.aio-pika"
title = "aio-pika"
severity = "conditional"
scopes = ["python", "messaging"]
version = "1.0.0"
description = "Reuse asynchronous RabbitMQ connections and channels through the existing aio-pika lifecycle."
rationale = "Creating a connection for every message adds handshake overhead and fragments recovery and shutdown handling."
category = "backend"
tags = ["aio-pika", "messaging", "python"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/messaging/aio-pika.md"]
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
# aio-pika

- Prefer `aio-pika` for high-level asynchronous RabbitMQ integrations in Python.
- Reuse existing connection/channel lifecycle abstractions and robust connection patterns rather than creating a new client per message.
