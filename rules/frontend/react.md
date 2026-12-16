+++
id = "frontend.react"
title = "React"
severity = "preferred"
scopes = ["frontend"]
version = "1.0.0"
description = "Compose React components around a clear owner for each piece of state."
rationale = "Storing both the input and a derived value creates two updates that must stay synchronized as props change."
category = "frontend"
tags = ["frontend", "react"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/frontend/react.md"]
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
# React

- For selected greenfield React work, prefer current stable React patterns and composition over duplicated state.
- Preserve existing framework architecture and state/data-fetching conventions unless a change is requested.
