+++
id = "quality.pytest"
title = "pytest"
severity = "preferred"
scopes = ["python", "quality"]
version = "1.0.0"
description = "Build isolated pytest cases with deterministic fixtures, timing and integration boundaries."
rationale = "Shared state and fixed sleeps make failures depend on execution order and machine speed."
category = "testing"
tags = ["pytest", "python", "quality"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/quality/pytest.md"]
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
# pytest

- Prefer pytest, pytest-asyncio for async behavior, fixtures/factories for reusable setup, and mocks only at genuine external boundaries.
- Avoid shared mutable test state and fixed sleeps; use deterministic synchronization and time controls.
- Test real error paths, transactions, retries, and integration boundaries where risk warrants it.
