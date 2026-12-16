# Configuration

[Русский](../ru/configuration.md) | **English**

## `.andycraft.toml`

The manifest determines which rules agents receive. Selecting technologies here leaves the application's stack unchanged.

Use **Project settings** in the [AndyCraft menu](cli.md#menu-and-catalog) to change just the context mode, byte limit, pinned modules or agent selection. Review the plan before confirming. Other project settings are preserved. After a manual TOML edit, preview `andycraft sync --dry-run` and apply the changes with `andycraft sync`.

[Legacy projects](../MIGRATION.md) use the same fields in `.ai-rules.toml`. The `[language]` table describes programming languages. Interface language is a user preference stored outside the project.

Main manifest fields

- `version` — manifest schema version
- `profile` — primary profile
- `rules_version` — rule pack version
- `ides` — ordered list of project agents
- `extra_profiles` — additional profiles
- `include_modules` and `exclude_modules` — modules to include or exclude explicitly
- `language`, `backend`, `data`, `messaging`, `security`, `frontend`, `ml`, and `infrastructure` — sections for technology settings

Example configuration for a FastAPI project with PostgreSQL and Docker

```toml
version = 1
profile = "custom"
rules_version = "0.4.0"
ides = ["cursor", "claude"]
context_mode = "compact"
always_modules = ["backend.fastapi"]
max_context_bytes = 16384

[language]
python = true

[backend]
fastapi = true

[data]
postgresql = true

[infrastructure]
docker = true
```

## Persistent context and budget

Put these fields at the top level, before the first TOML table. The byte limit above is an example. Choose a limit based on the [`andycraft explain --json` report](cli.md).

- `context_mode = "compact"` is the default for new `andycraft init` runs. The following modules stay in the persistent set when selected — `core.agent-behavior`, `core.external-actions`, `core.verification`, `security.baseline`, `security.secrets` and `quality.anti-cheating`. The first two are required. Use `andycraft context` for other selected topics.
- `always_modules` adds the listed modules to the persistent set. Selecting a topic through `include_modules` or `andycraft add` alone does not pin it. `exclude_modules` overrides `include_modules`. Excluding a required or pinned module is invalid.
- `context_mode = "full"` includes all selected modules in full. Omitting the field preserves `full`, including when [upgrading an existing project](../MIGRATION.md).
- `max_context_bytes` is an optional positive integer. The same limit applies separately to each agent. Exceeding it produces a `context_over_budget` warning in `doctor`. AndyCraft leaves the text intact. To remove the limit, enter `0` in the **Byte budget** menu or remove the field from TOML.

Additional fields include `selection_mode`, `max_context_tokens`, `models`, `scopes`, `progress_seconds` and `[pins]`. See the [registry quick start](../../README_EN.md#registry-and-updates).

## Profiles

Use `extra_profiles` to combine `minimal`, `backend`, `frontend`, `fullstack`, `devops`, `ml-ai`, `security-sensitive` and `production`.

`custom` is the minimal base used by the interactive wizard. It does not enable PostgreSQL, Redis, Docker, or Keycloak merely because a backend framework was selected.

Prebuilt profiles include `python-backend`, `fastapi-backend`, `django-backend`, `frontend-nextjs`, `ml-gpu-service`, and `fullstack-python`.

The language-independent `ai-app` profile extends `custom` with rules for model integrations, agent tools and MCP, and evaluations of models and agents.

`andycraft detect` looks for supported SDKs such as `openai`, `anthropic`, and `@modelcontextprotocol/sdk` in `pyproject.toml`, `requirements.txt`, and `package.json`. When it finds a match, it suggests `ai-app` alongside the detected stack or as the primary profile if no other profile matches. The wizard lets you select individual modules.

## Adapter selection

Eleven agent keys are available. Non-interactive `init` without `--ide` uses the original five — `codex`, `claude`, `cursor`, `copilot`, and `gemini`. The same defaults apply to older manifests without `ides`.

You can also select `opencode`, `junie`, `antigravity`, `zed`, `cline`, and `devin`. They [share AGENTS.md](agents/shared.md) with Codex.

`andycraft init --ide cursor --ide claude` saves only the selected agents. `andycraft sync` uses the saved list. `andycraft sync --ide gemini` overrides the selection for one run only. An empty list (`ides = []`) is invalid.

## Project files

Keep `.andycraft.toml` and `.andycraft/project.md` as regular files inside the project. Symlinks and NTFS junctions are rejected. Keep secrets out of the instructions because Cursor and Copilot receive copies of the project text. In `compact` mode, agents sharing `AGENTS.md` also get a copy in that file. All destinations are checked before writing. File replacements are atomic individually. On error the CLI attempts to restore changed files in reverse order. A process crash or concurrent edit may still require manual recovery.

- `.andycraft/generated.md` — the assembled rules
- `.andycraft/project.md` — project instructions maintained by your team
- Adapter files — instructions in each selected agent's format

Explicit user requests and project-specific instructions take precedence over generic preferences.
