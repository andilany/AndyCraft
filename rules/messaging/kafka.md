+++
id = "messaging.kafka"
title = "Kafka"
severity = "user_decision"
scopes = ["messaging"]
version = "1.0.0"
description = "Justify Kafka adoption with concrete retention, replay, throughput or partition-ordering needs."
rationale = "A retained event stream introduces partition management and consumer offsets that a simple work queue may never need."
category = "backend"
tags = ["kafka", "messaging"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/messaging/kafka.md"]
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
# Kafka

- Kafka introduction requires explicit user approval and a concrete justification such as high-throughput durable event streams, replay, partitioned ordering, or multi-consumer retention requirements.
- Prefer existing RabbitMQ/Redis infrastructure when it satisfies the actual workload.
- Never migrate queues/events to Kafka as a generic scalability upgrade.
