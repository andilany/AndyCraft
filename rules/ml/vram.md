+++
id = "ml.vram"
title = "VRAM Management"
severity = "conditional"
scopes = ["ml"]
version = "1.0.0"
description = "Manage model residency, cleanup and out-of-memory recovery across requests."
rationale = "Retained references and duplicate model copies can leave too little device memory for the next request."
category = "engineering"
tags = ["ml", "vram"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/ml/vram.md"]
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
# VRAM Management

- Treat VRAM as a bounded shared resource with explicit model lifecycle, allocation, cleanup, and failure recovery.
- Release references/caches when safe, observe VRAM usage, and avoid loading duplicate models per request.
- Define behavior for OOM, cancellation, partial failure, and worker restart.
