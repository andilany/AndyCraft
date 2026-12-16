+++
id = "backend.async-python"
title = "Async Python"
severity = "preferred"
scopes = ["python", "backend"]
version = "1.0.0"
description = "Keep blocking work off the event loop and bound concurrency in asynchronous services."
rationale = "A single blocking call can stall unrelated requests, while unbounded tasks can exhaust shared connections."
category = "backend"
tags = ["async-python", "backend", "python"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/backend/async-python.md"]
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
# Async Python

- Prefer async I/O end-to-end for network, database, messaging, and filesystem operations when libraries provide real async support.
- Never wrap blocking CPU work or sync-only libraries in fake async and assume the event loop is protected; isolate blocking work appropriately.
- Avoid blocking calls in ASGI request handlers and async consumers.
- Make cancellation, timeouts, graceful shutdown, and bounded concurrency explicit where relevant.
