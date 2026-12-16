+++
id = "architecture.architecture-decisions"
title = "Architecture Decisions"
severity = "user_decision"
scopes = ["architecture"]
version = "1.0.0"
description = "Compare architectural alternatives and obtain approval before changing established boundaries."
rationale = "Moving a boundary affects migration work and operational ownership beyond the files in the patch."
category = "engineering"
tags = ["architecture", "architecture-decisions"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/architecture/architecture-decisions.md"]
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
# Architecture Decisions

- Architecture is a user decision. Analyze alternatives, constraints, trade-offs, migration cost, and operational impact before recommending a direction.
- Never change an existing architecture, service boundary, communication style, or deployment topology without explicit user approval.
- Recommendations must be justified by current requirements rather than fashion or generic best-practice slogans.
