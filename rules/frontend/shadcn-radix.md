+++
id = "frontend.shadcn-radix"
title = "shadcn/ui and Radix UI"
severity = "preferred"
scopes = ["frontend"]
version = "1.0.0"
description = "Preserve accessible interaction and focus behavior when choosing or customizing UI primitives."
rationale = "A custom dialog can look correct while trapping keyboard users or losing their place after it closes."
category = "frontend"
tags = ["frontend", "shadcn-radix"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/frontend/shadcn-radix.md"]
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
# shadcn/ui + Radix UI

- Prefer shadcn/ui and Radix UI primitives for accessible greenfield component building when they fit the design.
- Preserve the project's existing component library and design system.
- Accessibility, keyboard behavior, focus management, and semantic HTML take priority over visual effects.
