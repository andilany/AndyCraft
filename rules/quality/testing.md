+++
id = "quality.testing"
title = "Testing"
severity = "required"
scopes = ["quality"]
version = "1.0.0"
description = "Choose regression, unit and integration tests by failure risk and observable behavior."
rationale = "A unit test can verify a decision while missing a transaction or permission error at the integration boundary."
category = "testing"
tags = ["quality", "testing"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/quality/testing.md"]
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
# Testing

- Use risk-based testing. Critical authentication, authorization, payments, migrations, concurrency, idempotency, distributed messaging, and data-integrity behavior deserve strong happy/error/boundary coverage.
- Bug fixes require a regression test when practical.
- Unit and integration tests are both required where they validate different failure boundaries.
- Coverage percentage is a signal, not the goal; never add meaningless tests solely to raise a number.
- Tests should verify behavior/contracts rather than incidental implementation details.
