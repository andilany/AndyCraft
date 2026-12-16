+++
id = "frontend.nextjs"
title = "Next.js"
severity = "preferred"
scopes = ["frontend"]
version = "1.0.0"
description = "Choose Next.js server and client boundaries around data ownership, caching and interaction."
rationale = "Moving an entire page to the browser can increase the JavaScript payload and shift data fetching away from the server cache."
category = "frontend"
tags = ["frontend", "nextjs"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/frontend/nextjs.md"]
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
# Next.js

- For greenfield full web applications when no frontend framework was selected, prefer current stable Next.js + React.
- Never migrate an existing Vue/Svelte/SPA/server-rendered stack to Next.js without explicit user approval.
- Choose server/client boundaries based on data ownership, caching, SEO, and interaction needs rather than making everything client-side.
