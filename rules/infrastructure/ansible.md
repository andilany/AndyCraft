+++
id = "infrastructure.ansible"
title = "Ansible"
severity = "conditional"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Keep host configuration changes repeatable, reviewable and subject to approval."
rationale = "A role may run more than once across many hosts, so an unconditional operation can repeat service disruptions across the fleet."
category = "devops"
tags = ["ansible", "infrastructure"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/ansible.md"]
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
# Ansible

- Use Ansible for repeatable host configuration when the project already uses it or host provisioning warrants configuration management.
- Make roles idempotent, secrets external, and changes reviewable; do not mutate hosts without explicit user approval.
