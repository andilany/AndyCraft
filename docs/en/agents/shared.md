# Shared AGENTS.md

[Русский](../../ru/agents/shared.md) | **English**

## Project integration

Select one or more agents during setup. This example configures four agents for a new project with the `ai-app` profile.

```bash
andycraft init --profile ai-app --ide opencode --ide junie --ide antigravity --ide devin
```

AndyCraft creates a single managed block in the root `AGENTS.md`, even when you also select [Codex](codex.md). Text outside the block is preserved. The `ides` list controls which files are generated. Any agent that supports `AGENTS.md` can read this file.

- `compact`, the default for new projects, embeds a short core, pinned modules and the contents of `.andycraft/project.md`. Empty project text and the unchanged template are omitted. Use `andycraft context` for other selected topics.
- `full` directs agents to `.andycraft/generated.md` and `.andycraft/project.md`. A plain Markdown reference alone cannot guarantee that the agent loads a file.

Run `andycraft sync` after editing instructions and review `AGENTS.md` before publishing. The [budget](../configuration.md) applies separately to each selected agent.

## How agents read instructions

| Key | Default behavior |
| --- | --- |
| `codex` | [OpenAI Codex](https://learn.chatgpt.com/docs/agent-configuration/agents-md) gives priority to `AGENTS.override.md` in the same directory. |
| `opencode` | [OpenCode](https://opencode.ai/docs/instructions) reads `CLAUDE.md` only if that directory has no `AGENTS.md`. |
| `junie` | [JetBrains Junie](https://junie.jetbrains.com/docs/environment-variables.html) uses `.junie/AGENTS.md` exclusively when present. If you select `junie`, `andycraft doctor` warns about this override. |
| `antigravity` | [Google Antigravity](https://antigravity.google/docs/rules/) supports `AGENTS.md` and `GEMINI.md`. Each rule file is limited to 24,000 bytes. |
| `devin` | [Devin CLI](https://docs.devin.ai/cli/extensibility/rules) loads `AGENTS.md` in every session. |

## Global bootstrap

Of these five agents, only Codex supports [`andycraft bootstrap`](codex.md). For the other four, select the agent in the wizard or pass `--ide` to `andycraft init`.
