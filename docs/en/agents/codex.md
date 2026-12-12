# OpenAI Codex

[Русский](../../ru/agents/codex.md) | **English**

## Project integration

For Codex, AndyCraft updates the [shared AGENTS.md block](shared.md). The `compact` mode embeds project instructions and a short core. The `full` mode keeps references to the generated snapshot and the project file.

```bash
andycraft init --ide codex
andycraft sync
```

Run `andycraft sync` after editing `project.md`. If a root `AGENTS.override.md` exists, `andycraft doctor` warns that Codex may skip `AGENTS.md`. Check which file your project should use.

## Global bootstrap

```bash
andycraft bootstrap --ide codex
```

AndyCraft updates `$CODEX_HOME/AGENTS.md` or `~/.codex/AGENTS.md` when the environment variable is unset.
