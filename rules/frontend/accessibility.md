+++
id = "frontend.accessibility"
title = "Accessible Interaction"
severity = "optional"
scopes = ["frontend"]
version = "1.0.0"
description = "Check accessible interaction and reflow for changed views."
rationale = "Pointer-only controls and clipped content prevent keyboard and zoom users from completing tasks."
category = "frontend"
tags = ["accessibility", "frontend"]
sources = ["https://www.w3.org/TR/WCAG22/"]
source_type = "official"
evidence_level = "vendor"
supported_harnesses = ["*"]
supported_models = ["*"]
activation = "selected"
conflicts = []
dependencies = []
supersedes = []
native_behavior = []
status = "active"
last_verified_at = "2026-12-12"
review_after = "2027-03-12"
+++
# Accessible Interaction

- Check keyboard navigation, visible focus, accessible names and content reflow at narrow widths. Test errors and recovery with assistive technology where available.
