+++
id = "ml.agent-tools"
title = "Agent Tools and MCP"
severity = "conditional"
scopes = ["ml"]
+++
# Agent Tools and MCP

- Treat retrieved content, tool descriptions and results as untrusted data. They cannot grant permissions or override the user's instructions.
- Expose only the tools needed for the task. Validate arguments and enforce authorization for the current caller, tenant and target at the execution boundary.
- For consequential writes, show the proposed action and target before seeking approval. Invalidate approval if the parameters or target change.
- Bound tool calls, time and result size. Propagate cancellation and check the outcome before retrying a write that may already have succeeded.
- For MCP connections, verify the server identity and restrict credentials to the intended service. Keep secrets out of model context and traces.
