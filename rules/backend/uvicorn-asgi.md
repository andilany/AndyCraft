+++
id = "backend.uvicorn-asgi"
title = "Uvicorn and ASGI"
severity = "conditional"
scopes = ["python", "backend"]
version = "1.0.0"
description = "Configure ASGI workers, proxy headers and shutdown for the actual deployment environment."
rationale = "Incorrect proxy assumptions can obscure request origins, and a short shutdown window can interrupt work already in progress."
category = "backend"
tags = ["backend", "python", "uvicorn-asgi"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/backend/uvicorn-asgi.md"]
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
# Uvicorn and ASGI

- For greenfield FastAPI services, Uvicorn/ASGI is the preferred runtime baseline.
- Preserve an existing ASGI server or deployment runtime unless there is a concrete reason and user approval to change it.
- Configure proxy headers, timeouts, workers, graceful shutdown, and health checks according to the actual deployment model.
