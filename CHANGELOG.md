# Changelog

## [Unreleased]

- Keep the topic menu and `andycraft context` consistent with installed rule versions and checksums. An unavailable revision no longer prevents browsing other topics.
- Replay the F1 comparison offline with `scripts/evaluate.py routing-report`. Distinguish an explicit decision to skip a guide from a missing tool call.
- Detect duplicate enabled skill names in a local Codex `skills/list` response for the current directory with `andycraft doctor --codex-skills PATH`.
- Compare persistent rule bullets against an explicitly selected local file with `andycraft explain --compare-instructions PATH`. No instructions are removed or uploaded.
- Report paired v3 changes by task and repeat, including strict regressions and token deltas on complete blocks.
- Version and validate the bundled rule registry, index it locally, explain decisions and track sources separately from project installations.
- Support combined profiles, model and scope filters, token budgets, Zed, Cline and selective Antigravity guidance. Share compact instructions across cooperating clients.
- Detect managed edits with a project lock. Preview updates, pin bundled rule versions and restore the previous installation with `rollback`.
- Guard project writes across processes and add `recover --dry-run` and `recover` for interrupted installations, updates, rollbacks, removals and migrations.
- Report independent catalog digest checks in JSON and reject mismatched or reused evaluation trials.
- Add an opt-in source review workflow and controlled A–D evaluation scenarios. No model performance claims accompany this change.
- Preserve existing empty shared files, whitespace and missing final newlines during removal and rollback of newly managed entries.
- Probe Codex instruction delivery without a model call. Add an optional evaluation protocol with separate holdout, security, semantic and infrastructure results.

## [0.4.0]

- Start new CLI projects in `compact` mode. Keep specialist topics available through `andycraft context [MODULE]`, pin essential modules with `always_modules` or opt into `--context full`. Existing manifests without a mode retain full delivery.
- Embed project instructions and the compact core in the shared `AGENTS.md` block. Review tracked files after syncing. Keep secrets out of `project.md`.
- Use `andycraft facts` to inspect local evidence and `facts --source PATH` to track changes to reviewed sources. Discovered commands are never executed.
- Inspect intended per-agent inputs with `explain --json`. Set `max_context_bytes` to make budget warnings actionable in CI with `doctor --strict`.
- Detect conflicting selections, retained adapters outside the manifest and Codex overrides. Reject ambiguous layouts, nested block markers and hard-linked project inputs. Preserve snapshots without a manifest and files that only quote ownership markers.
- Put Copilot YAML frontmatter before the ownership marker. Keep global bootstrap optional and remove overlapping workflow and scope reminders from the global core.
- Add an offline evaluation pilot for two historical defects and an explicit results format. No model performance claims are made.

- Renamed `ai-engineering-rules` to **AndyCraft**. Install the `andycraft` package and replace `airules` with `andycraft` in scripts.
- New projects use `.andycraft.toml` and `.andycraft/`. Run `andycraft sync` in existing projects to refresh managed instructions while keeping their original paths and user-owned `project.md`.
- Offer a reviewed migration for projects with `.ai-rules.toml`. Preview with `andycraft migrate --dry-run` and confirm with `andycraft migrate`. Refuse conflicting layouts and changed inputs.
- Open `andycraft` for a Russian or English keyboard menu with context, agent, pin and budget settings. Use `--lang en` or `--lang ru` for one invocation. Plain terminals retain numbered prompts.
- Search agents, profiles and rules with `andycraft catalog [QUERY]`. Use `--json` for scripts.
- Select OpenCode, JetBrains Junie, Google Antigravity and Devin CLI alongside Codex. These agents share one managed block in `AGENTS.md`. Existing default selections are preserved.
- Detect common AI and MCP SDKs in Python and JavaScript projects and add the `ai-app` profile for model integrations, tool permissions and evaluations.
- Check generated files with `andycraft sync --check` and use `andycraft doctor --strict --json` to fail CI on warnings or errors.
- Keep existing manifests on repeated initialization, respect nested project roots, validate configuration types and check all write and delete destinations before applying a plan.

## [0.3.2] — 2026-08-09

- Added guided project-specific onboarding: new `.ai-rules/project.md` files start with an explicit incomplete marker and a structured template for project purpose, architecture, workflow, verification, business, operational, and approval constraints.
- `airules init` now prints a ready-to-use prompt for the user's own AI coding agent so repository-specific instructions are completed collaboratively instead of being left as an empty template.
- `airules doctor` now reports `project_rules_incomplete` until the onboarding marker is removed after the user confirms the project instructions.
- Removed the obsolete Cursor global bootstrap helper and `~/.ai-rules/cursor-user-rules.txt`; Cursor is now project-only through `.cursor/rules/airules-*.mdc`, and explicit `bootstrap --ide cursor` points users to `airules init --ide cursor`.
- Removed the obsolete legacy Cursor renderer while retaining safe cleanup of old airules-owned `.cursor/rules/engineering.mdc` files during upgrade/sync.
- Centralized the project instructions template and onboarding status logic so sync and doctor use one contract.
- Shortened the Russian and English README files and moved detailed usage, configuration, project onboarding, CLI, and agent integration guidance into paired `docs/ru/` and `docs/en/` documentation.

## [0.3.1] — 2026-08-08

- Added an interactive `airules init` wizard with detection-based defaults and selective rule families.
- Added the minimal `custom` profile so interactive setup does not pull unrelated backend, data, infrastructure, or authentication rules.
- Added `airules reconfigure` with a destructive-change preview, required confirmation before reset, a fresh setup wizard, and a final apply confirmation.
- Reconfiguration now removes stale airules-owned adapters while preserving unrelated project files and `.ai-rules/project.md`.
- Added `airules uninstall` with an explicit deletion/modification preview and required `[y/N]` confirmation.
- Added `airules uninstall --purge` for explicitly deleting the user-owned `.ai-rules/project.md` file.
- Added `--yes`, `--dry-run`, and `--interactive/--no-interactive` lifecycle controls while preserving existing `--profile` and `--ide` automation workflows.
- Restored the aggregate `SyncResult.changed` compatibility property used by lifecycle and end-to-end callers.
- Fixed Cursor `.mdc` generation so YAML frontmatter starts at the first byte and the airules ownership marker is written after the closing frontmatter delimiter, restoring Cursor rule discovery while preserving safe managed cleanup.

## [0.3.0] — 2026-08-08

- Changed the project license to MIT for the public repository.
- Added enforced release metadata validation via `scripts/check_release.py`.
- Added tag-driven GitHub Release automation with tests, package build, wheel smoke test, and release artifact upload.
- Added the documented release process; `CHANGELOG.md` is the single source for GitHub Release notes.
- Removed internal `docs/superpowers/` artifacts and duplicate `docs/releases/` files from the public tree.
- Added native modular adapters for Cursor, Claude Code, and GitHub Copilot.
- Added `copilot` as a repeatable `--ide` target for project init/sync and global bootstrap.
- Cursor now renders thematic `.cursor/rules/airules-*.mdc` files and migrates the old owned `engineering.mdc` adapter.
- Claude now renders `.claude/rules/airules/*.md` and keeps a short root `CLAUDE.md` project-instruction entrypoint.
- Copilot now renders `.github/copilot-instructions.md` plus `.github/instructions/airules/*.instructions.md`.
- Added safe scoped deletion for stale airules-owned native files; unrelated project rules remain untouched.
- Updated doctor to validate selected native adapter file sets, stale rules, and conflicts.
- Updated bootstrap for Claude native user rules and Copilot CLI user-level instructions.

## 0.2.3 — 2026-08-08

- Fixed `airules doctor` to validate only adapters selected by persisted `manifest.ides`.
- Cursor-only projects no longer report Codex, Claude, or Gemini adapters as outdated.
- Preserved legacy behavior: manifests without `ides` still validate all supported adapters.
- Added regression coverage for selective and legacy doctor behavior.

## 0.2.2 — 2026-08-08

- Added whole-catalog integrity validation across profiles, required core rules, and every manifest feature mapping.
- Incomplete packaged rule catalogs now report all missing canonical modules in one error instead of failing one module at a time.
- Added regression coverage for missing infrastructure mappings.
- Release validation now includes an installed-package smoke with Docker Compose detection and Cursor-only initialization.

## 0.2.1 — 2026-08-08

- Fixed the published `dev` rule catalog by restoring the missing `rules/infrastructure/` category.
- Restored `infrastructure.docker`, required by the `python-backend` profile.
- No project files or adapter-selection behavior changed.

## 0.2.0 — 2026-08-08

- Added repeatable `--ide` selection for `init`, `sync`, and `bootstrap`.
- Persist selected project adapters in `.ai-rules.toml` while keeping legacy manifests backward-compatible.
- Added temporary `sync --ide ...` overrides that do not change persisted IDE selection.
- Prevented unselected existing adapter files from being deleted or rewritten.
- Added IDE validation, ordered de-duplication, filtered Cursor bootstrap notes, and regression coverage.

## 0.1.0 — 2026-08-08

- Added modular canonical engineering rules and profile system.
- Added `airules bootstrap`, `init`, `sync`, `add`, `detect`, `explain`, and `doctor`.
- Added native adapters for Codex, Claude Code, Gemini CLI, and Cursor.
- Added safe managed blocks, atomic scoped writes, dry-run mode, stack detection, and project-owned overrides.
- Added Python/FastAPI/Django, frontend, ML/GPU, security, messaging, data, testing, and infrastructure rules.
