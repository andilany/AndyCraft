+++
id = "frontend.zustand"
title = "Zustand"
severity = "preferred"
scopes = ["frontend"]
version = "1.0.0"
description = "Reserve shared client stores for state that spans components and belongs to the browser."
rationale = "Duplicating URL parameters or server data in global state makes navigation and cache updates compete for ownership."
category = "frontend"
tags = ["frontend", "zustand"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/frontend/zustand.md"]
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
# Zustand

- Prefer Zustand for small explicit client-side global state when React state/context is insufficient.
- Do not use global state for data that belongs to the server cache or URL without a reason.
