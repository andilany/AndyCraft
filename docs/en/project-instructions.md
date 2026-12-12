# Project-specific instructions

[Русский](../ru/project-instructions.md) | **English**

Use `.andycraft/project.md` for verified facts and decisions your team has confirmed. Summarize the product purpose, architectural boundaries, business constraints, required verification commands and actions that need approval.

`andycraft sync` and `andycraft reconfigure` never overwrite a completed `project.md`.

## Onboarding status

A new file carries an incomplete status marker.

```html
<!-- andycraft:project-status=incomplete -->
```

While the marker remains, `andycraft doctor` reports `project_rules_incomplete`. The user or their AI agent removes the marker only after onboarding is complete.

## Complete it with your own AI

After `andycraft init`, the CLI prints a ready-to-use prompt. Give it to Cursor, Claude Code, Codex, Copilot, or Gemini while the repository is open.

Ask the agent to inspect the repository structure, configuration, tests and documentation, separate verified facts from proposals, and group any unresolved questions. Review the proposed text first. After approval, the agent updates only `project.md` and removes the marker.

## Track evidence

```bash
andycraft facts --json
andycraft facts --source pyproject.toml
```

The first command returns observations with `key`, `confidence` and `evidence`. It can identify pytest configuration, known script names in `package.json` and directories for tests, ADRs and GitHub Actions. The presence of a script does not establish its suitability. AndyCraft neither runs it nor adopts it as a requirement.

The second command prints a comment with the file path and a SHA-256 digest of its text. Choose an existing source. Copy the output onto its own line next to the verified fact. Use `--source` separately from `--json`. Supply a project-relative path with `/` separators and no spaces. Sources must be regular UTF-8 files of supported text types up to 256 KiB. Paths suggesting sensitive content are rejected. The root `AGENTS.md` and `.github/copilot-instructions.md` cannot be sources because each could end up embedding its own hash. A project may contain up to 32 markers.

`doctor` warns about missing or changed files (`source_missing`, `source_changed`). An invalid marker or conflicting hashes for the same path produce errors (`source_invalid`, `source_conflict`). The digest covers the entire text with normalized line endings. Check the statement against the source before refreshing the marker. A matching hash alone cannot establish that the statement is true.

## Recommended sections

- Project purpose
- Architecture and boundaries
- Development workflow
- Testing and verification
- Business constraints
- Operational constraints
- Changes requiring explicit approval

After each edit, refresh the copies of these instructions and check the project.

```bash
andycraft sync
andycraft doctor
```

Review the diff before publishing. Generated files may contain copies of your text even if Git ignores `project.md`.

## Removal

The default `andycraft uninstall` preserves `.andycraft/project.md`. The following command also deletes it.

```bash
andycraft uninstall --purge
```
