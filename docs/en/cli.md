# CLI reference

[Русский](../ru/cli.md) | **English**

## Project commands

| Command | Purpose |
| --- | --- |
| `andycraft` / `andycraft menu` | open the project menu |
| `andycraft catalog [QUERY]` | search agents, profiles and rules by ID or description |
| `andycraft version` / `andycraft --version` | print the CLI version |
| `andycraft detect` | show detected stack signals and suggested profiles |
| `andycraft facts [--json]` | list local observations and evidence without running discovered commands |
| `andycraft facts --source PATH` | print a source marker for [project instructions](project-instructions.md) |
| `andycraft init` | set up AndyCraft in the project. Opens the wizard in a terminal |
| `andycraft migrate [--dry-run] [--yes]` | move a project from `.ai-rules.toml` to the [new layout](../MIGRATION.md) |
| `andycraft sync` | refresh the generated snapshot and selected adapters |
| `andycraft context [MODULE]` | list selected topics or read a single module |
| `andycraft explain [--compare-instructions PATH] [--json]` | inspect rule selection, context size and overlap with a chosen file |
| `andycraft doctor [--codex-skills PATH]` | check configuration, sources, budgets, adapters and an optional Codex snapshot without writing |
| `andycraft add NAME` | add a profile or canonical rule |
| `andycraft reconfigure` | rebuild configuration with previews and confirmations |
| `andycraft uninstall` | preview and remove project files and settings managed by AndyCraft |

### Menu and catalog

In an interactive terminal, `andycraft` and `andycraft menu` open the menu. Russian is the initial default. Use **Язык интерфейса / Language** to save English for future interactive sessions. Only an explicit menu choice writes the `language` file in the user directory returned by `typer.get_app_dir("andycraft")`. For one invocation, put `--lang en` or `--lang ru` **before the command**, as in `andycraft --lang en menu`. Some technical messages and module names remain in English.

| Action | Keys |
| --- | --- |
| Move to an item | ↑ and ↓, `k` and `j`, or an item number |
| Jump to an end of the list or move a page | Home and End, Page Up and Page Down |
| Open an item or accept a selection | Enter |
| Choose Yes or No at a confirmation prompt | `Y` or `N`, then Enter |
| Go back, cancel the wizard or exit the main menu | Esc, ← or `q` |
| Toggle an item in a multiple selection | Space |
| Select all, clear all or restore suggestions | `A`, `N` or `F`, respectively |

With redirected input or output, `andycraft` alone prints help. An explicit `andycraft menu` uses line input and defaults to English. `TERM=dumb` also enables line input. Enter a menu number or use `0` or `q` to return. The wizard accepts numbers separated by commas or spaces, ranges such as `1,3-5`, and `all` or `none` (also `все` or `нет`). A blank response accepts the suggested selection.

In an initialized project, the menu lets you find profiles and rules, read individual modules, inspect facts, generate a source marker and retrieve the setup prompt for `project.md`. Use [project settings](configuration.md) to adjust agents and context without repeating the wizard.

```bash
andycraft catalog
andycraft catalog agent --json
andycraft add ml.evaluations --dry-run
andycraft add ai-app
```

`catalog --json` returns an array of records with `kind`, `id` and `description`. Searches ignore case and return `[]` for no matches.

### init

```bash
andycraft init
andycraft init --profile fastapi-backend --ide cursor
andycraft init --no-interactive --profile fastapi-backend --ide cursor --context full
andycraft init --dry-run
```

The default is `--context compact`. Use `--context full` for the [full set](configuration.md). Repeat `--ide` to select multiple agents. Passing `--profile` or `--ide` disables the wizard by default. With `--interactive` the supplied profile is the base for additional rules and the specified agents are preselected. With a lock file, repeating the same non-interactive `init` reuses existing settings. For older manifests without a lock, preview `andycraft diff` and run `sync`. Use `reconfigure` to replace the configuration.

Additional options include `--model`, `--extra-profile`, `--scope`, `--mode`, `--progress-seconds`, `--max-context-tokens` and `--json`. See [registry commands](../../README_EN.md#registry-and-updates).

Use `andycraft rollback --dry-run` for the last completed update. For an interrupted write, preview `andycraft recover --dry-run --json` from the affected project and review the proposed paths before running `andycraft recover`. Keep your local recovery journal private.

### sync

```bash
andycraft sync
andycraft sync --ide claude
andycraft sync --dry-run
```

`sync --ide` overrides the agents for one sync and leaves the saved `ides` unchanged. If managed instructions remain for an agent outside the selection, `doctor` can report `unselected_adapter`. Check the saved selection or review `andycraft reconfigure --dry-run`.

For `.ai-rules.toml` projects, `sync` keeps the legacy paths. To [move to the new layout](../MIGRATION.md), back up your project instructions and agent files, review `andycraft migrate --dry-run`, then confirm `andycraft migrate`. The `--yes` flag skips confirmation. Text output from `sync` and `doctor` may suggest migration. Neither `sync --check` nor `doctor --json` prompts for it.

### Read a topic and measure context

```bash
andycraft context
andycraft context backend.fastapi
andycraft explain --json
```

`context` and the “Read a topic” menu list available modules for the nearest project. When a lock file exists, both check the installed version and content hash. Newly selected modules or changed content appear after syncing. If a topic is missing, review `andycraft diff` and check that the installed revision is available. Other topics remain accessible. Pass an exact ID to read one module. The example requires `backend.fastapi` to be selected. The command rejects arbitrary paths and leaves the configuration unchanged.

In the `explain` JSON report, `rules` includes the selection source (`source`), file path, pin status (`pinned`) and delivery (`persistent` or `on_demand`). The `agents` object lists planned files, sizes and total UTF-8 bytes for each agent. Each path counts once per agent, including explicit file references and text outside the managed block. `estimated_tokens` divides bytes by four and rounds up. Actual loading, total tokens spent on the task and compliance remain unmeasured.

To compare against personal instructions, run `andycraft explain --compare-instructions "$HOME/.codex/AGENTS.md" --json`. Select the actual file if you use CODEX_HOME or AGENTS.override.md. The optional comparison reads a regular, unlinked UTF-8 file up to 256 KiB locally and leaves files and budgets unchanged.

Only this option adds `instruction_overlap`. It counts each persistent rule line starting with `- ` that occurs verbatim in the reference. Repeated lines in the reference count once. The result gives the total bullet count, matches by rule ID and UTF-8 bytes of matching lines excluding line endings. Loading and token savings remain unknown. Other contributors may still need the same rules.

### CI checks

```bash
andycraft sync --check
andycraft doctor --strict --json
```

Both checks are read-only. `sync --check` exits with 1 on pending changes or errors and 0 when up to date. A regular `--dry-run` succeeds even if changes are pending.

`doctor` exits with 1 on errors, and also on warnings when `--strict` is set. A missing, empty or incomplete `.andycraft/project.md` triggers a warning. Use `--json` to receive an array of records with `level`, `code` and `message`. Use strict mode in CI to catch a changed source or an exceeded `max_context_bytes` limit. Run application checks separately.

**Duplicate names in Codex.** From the directory you want to check, run `andycraft doctor --codex-skills PATH --json` with a fresh [skills/list response](../research/HARNESSES.md#результат-проверки) or its result object. Keep this file private because it can contain personal paths and descriptions. Use one regular, unlinked UTF-8 file up to 256 KiB. AndyCraft never starts the client or opens paths listed in the snapshot.

Only enabled entries for the exact working directory count. `duplicate_codex_skill` identifies names enabled at distinct paths and their one-based row numbers in skills. Review those paths in Codex, disable any unwanted entry there and refresh the snapshot. `codex_skills_invalid` means discovery could not be verified, for example due to reported errors or a different cwd. `codex_skills_checked` means no duplicate enabled names were found in that snapshot. Actual activation remains unknown.

From a subdirectory, project commands use the nearest manifest or Git boundary. The `init` command always targets the working directory.

### reconfigure

The command previews replacements. It keeps `project.md`, `always_modules`, `max_context_bytes` and the current `context_mode` unless you override the mode with `--context`. Select the profile, agents, technology settings and remaining modules again. To change only the mode, use [project settings](configuration.md).

```bash
andycraft reconfigure
andycraft reconfigure --dry-run
andycraft reconfigure --yes
```

### uninstall

```bash
andycraft uninstall
andycraft uninstall --dry-run
andycraft uninstall --yes
andycraft uninstall --purge
```

Uninstall preserves `project.md` by default. The `--purge` flag deletes it too.

## Global bootstrap

```bash
andycraft bootstrap
andycraft bootstrap --ide codex --ide claude
andycraft bootstrap --dry-run
```

The menu lets you preview and confirm changes to user-level files for Codex, Claude Code, GitHub Copilot and Gemini CLI. When invoking `bootstrap` directly, pass `--dry-run` to preview. Cursor only supports project setup through `andycraft init --ide cursor`.
