+++
id = "core.workflow"
title = "Engineering Workflow"
severity = "required"
scopes = ["all"]
version = "1.1.0"
description = "Trace affected interfaces and validate each meaningful change against its contract."
rationale = "Small independently verifiable steps make it easier to isolate which change introduced a regression."
category = "task-execution"
tags = ["core", "workflow"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/core/workflow.md"]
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
# Engineering Workflow

- Identify affected boundaries, implement in verifiable increments and validate the changed behavior. Consult the smallest relevant part of the project contract.
