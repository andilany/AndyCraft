# AndyCraft

[Русский](README.md) | **English** · [MIT License](LICENSE)

**Intelligence meets craftsmanship.**

AndyCraft is a local CLI in the AndyForge ecosystem for teams using multiple coding agents. Record project decisions once, inspect how much context each agent receives and catch changes to the sources of those decisions in CI.

For example, a discount policy recorded in an architecture decision belongs in your project instructions. Database migration advice is useful when the schema changes. The default `compact` mode keeps specialist topics available on demand.

## Install

**The registry is currently available from this checkout.** On Windows, Linux and macOS use [installation from source](#install-from-source). The hosted installer below follows published releases.

Open your project root in Bash on Linux or Git Bash on Windows. Both x64 and ARM64 are supported. For WSL, follow the Linux instructions.

```bash
curl -fsSL https://andycraft.andyforge.com/install | bash
```

The [installer](https://andycraft.andyforge.com/install) uses `uv` to install AndyCraft for your user account without `sudo`, downloading Python 3.13 if needed. In an interactive terminal it opens the menu in the current project. To install without opening the menu, use this command instead.

```bash
curl -fsSL https://andycraft.andyforge.com/install | bash -s -- --no-launch
```

Run `andycraft` to open the menu again. If your current shell cannot find the command, [add its directory to PATH](docs/en/getting-started.md#the-andycraft-command-in-bash).

### Install from source

With Python 3.13+ and `uv`, you can install a local version from the root of a reviewed [AndyCraft checkout](https://github.com/andilany/AndyCraft).

```bash
uv tool install .
andycraft version
```

To try the CLI without installing it globally, run `uv run --locked andycraft --help`. Core features run locally without API keys, an AndyForge account or a background service.

### Switching to AndyCraft

Run `andycraft` in a project with `.ai-rules.toml`. The menu offers to preview the upgrade, keep the current layout or exit. Review the file list and confirm before anything moves. You can also use these commands.

```bash
andycraft migrate --dry-run
andycraft migrate
```

Migration to `.andycraft.toml` keeps the agent selection, context mode and `project.md` content. Manifests without `context_mode` retain `full`. You can defer migration and keep using `andycraft sync` on the original paths. Update scripts to call `andycraft` in place of `airules`. See the [migration and recovery guide in Russian](docs/MIGRATION.md).

## Quick start

Open **the project you want to configure**. Run `andycraft --lang en` for English. The first interactive launch defaults to Russian. Use the arrow keys to navigate, Space to toggle choices, Enter to confirm and Esc to go back or cancel setup. **Project settings** lets you change agents, delivery mode, byte budget and pinned modules. See the [keyboard and command reference](docs/en/cli.md).

To specify a profile and agents directly, run the following commands.

```bash
andycraft init --profile fastapi-backend --ide codex --ide claude --dry-run
andycraft init --profile fastapi-backend --ide codex --ide claude
andycraft facts
```

1. Review the observed stack, verification settings and documentation. Choose `custom` at setup if none of the bundled profiles fit.
2. Fill in `.andycraft/project.md` with component boundaries, business constraints, verification commands and actions that require approval. Remove the incomplete marker after reviewing the text.
3. To track a decision, run `andycraft facts --source docs/adr/discounts.md` with the path to your own source. Paste the resulting comment on a separate line below the requirement. If the file changes, `doctor` will flag it for review.
4. Run `andycraft sync` and inspect the diff. **Keep secrets out of instructions.** Even an ignored project file can be copied into tracked agent files.

## Registry and updates

Run `andycraft detect --json` to inspect local signals. Start with `andycraft diff` if you already have an AndyCraft manifest. For a new installation, combine profiles and repeat `--ide` to select clients.

```bash
andycraft registry validate
andycraft init --profile backend --extra-profile production --ide codex --ide claude --ide zed --model gpt-6.3-astra
andycraft rules search --tag astra
andycraft rules info behavior.independent-judgment
andycraft rules explain behavior.independent-judgment
andycraft update --check --json
andycraft diff
andycraft update
```

The three Codex prompt excerpts are opt-in. Use `andycraft rules enable behavior.progress-updates --dry-run` to preview a rule, then omit `--dry-run` to apply it. Set `progress_seconds` in the manifest to adjust the interval. Use `rules disable ID`, `rules pin ID VERSION` and `rules unpin ID` to manage a selection. The optional `max_context_tokens` budget applies per client. Choose `--mode minimal|balanced|strict|custom` separately from delivery via `--context compact|full`.

Keep `.andycraft/rules.lock.json` with the project. Exclude the local `.andycraft/rollback.json` backup from publication. Use `andycraft rollback --dry-run` to inspect the last update and `andycraft rollback` to restore it. Local managed edits block writes until reviewed. The registry works offline. Only `registry refresh` contacts approved official pages. See the [registry guide](docs/REGISTRY.md) and [monitoring workflow](docs/REGISTRY_SOURCES.md) in Russian.

After an interrupted write, wait for other AndyCraft processes to exit. If `andycraft doctor` reports `interrupted_transaction`, run `andycraft recover --dry-run` and review the paths. Use `andycraft recover` to restore the previous files from your own local journal. Keep `.andycraft-transaction.json` private. Recovery stops if a file has been independently edited.

## Main commands

| Task | Command |
|---|---|
| Inspect persistent and on-demand rules and their origins | `andycraft explain` |
| Check planned file sizes for each agent | `andycraft explain --json` |
| List selected topics and read one | `andycraft context` · `andycraft context backend.fastapi` |
| Search the catalog and add a topic | `andycraft catalog ml` · `andycraft add ml.evaluations` |
| Preview changes or revise your selection | `andycraft sync --dry-run` · `andycraft reconfigure` |
| Remove managed files and keep `project.md` | `andycraft uninstall` |

New projects start in `compact` mode. Choose `init --context full` to deliver every selected rule up front. At the top level of `.andycraft.toml`, `always_modules` pins selected topics and `max_context_bytes` sets a per-agent byte budget. See [configuration](docs/en/configuration.md).

## CI checks

```bash
andycraft sync --check
andycraft doctor --strict --json
```

Both commands are read-only. The first detects drift from the planned output. The second checks project state, source references and context budgets. Keep existing code checks, business invariant tests and permissions in place. AndyCraft does not run discovered commands, install hooks or certify agent compliance.

## Agents and documentation

[Codex](docs/en/agents/codex.md), OpenCode, Cline, Zed, JetBrains Junie, Google Antigravity and Devin CLI share [AGENTS.md](docs/en/agents/shared.md). [Claude Code](docs/en/agents/claude.md), [Cursor](docs/en/agents/cursor.md), [GitHub Copilot](docs/en/agents/copilot.md) and [Gemini CLI](docs/en/agents/gemini.md) have dedicated formats. Global `bootstrap` is optional.

- [Getting started](docs/en/getting-started.md) · [Project instructions](docs/en/project-instructions.md) · [CLI reference](docs/en/cli.md)
- Product notes in Russian — [Vision](docs/PRODUCT_VISION.md) · [Architecture](docs/ARCHITECTURE.md) · [Roadmap](docs/ROADMAP.md)
- Research in Russian — [Baseline](docs/research/BASELINE_AUDIT.md) · [Agent capabilities](docs/research/HARNESSES.md) · [Alternatives](docs/research/COMPETITIVE_ANALYSIS.md) · [Model guidance](docs/research/MODEL_GUIDANCE_RESEARCH.md) · [A–D pilot](docs/EVALUATION.md)

Local measurements cover file sizes. The impact on model performance, cost and time remains unmeasured.
