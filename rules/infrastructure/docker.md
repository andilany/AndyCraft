+++
id = "infrastructure.docker"
title = "Docker"
severity = "preferred"
scopes = ["infrastructure"]
version = "1.0.0"
description = "Build reproducible containers with a small runtime image and explicit permissions."
rationale = "An unbounded build context can package local files, and a moving base image can change runtime behavior between builds."
category = "devops"
tags = ["docker", "infrastructure"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/infrastructure/docker.md"]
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
# Docker

- Prefer reproducible container builds for deployable services in this profile.
- Use minimal runtime images, non-root users where practical, explicit health/runtime config, pinned compatible base versions, and `.dockerignore`.
- Do not rewrite existing containerization unrelated to the task.
