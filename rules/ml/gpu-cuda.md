+++
id = "ml.gpu-cuda"
title = "GPU and CUDA"
severity = "conditional"
scopes = ["ml"]
version = "1.0.0"
description = "Separate hardware-independent checks from tests that require the target CUDA device."
rationale = "Small CPU fixtures can verify data contracts cheaply, but they cannot exercise device kernels or GPU memory limits."
category = "engineering"
tags = ["gpu-cuda", "ml"]
sources = ["https://github.com/andilany/AndyCraft/blob/47d54e84e812fc933befa991a85a22bfd2f256a0/rules/ml/gpu-cuda.md"]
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
# GPU / CUDA

- Isolate CUDA/GPU-specific dependencies and make device requirements explicit.
- Before expensive GPU execution, prefer CPU-safe unit tests, contract tests, mocks/fakes of model boundaries, import/startup validation, and small deterministic fixtures when they can prove correctness.
- Real GPU tests remain necessary for device-specific kernels, memory behavior, model loading, and performance-critical integration paths.
