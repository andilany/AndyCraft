# GitHub Copilot

[Русский](../../ru/agents/copilot.md) | **English**

## Project integration

```bash
andycraft init --ide copilot
andycraft sync
```

In a standalone installation, AndyCraft embeds `.andycraft/project.md` in its managed block in `.github/copilot-instructions.md`. Edit the source file and run `andycraft sync`. Text outside the block stays intact.

Files in `.github/instructions/andycraft/*.instructions.md` start with [YAML frontmatter](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-custom-instructions) setting `applyTo: "**"`. In `compact` mode they contain the short core and modules pinned in `always_modules`. If any rules are available on demand, the core includes a hint to run `andycraft context [MODULE]`. In `full` mode the files include all selected rule groups. See [migration](../../MIGRATION.md) for existing projects.

[Path-specific instruction support](https://docs.github.com/en/copilot/reference/custom-instructions-support) varies by client. Even with `**`, Copilot CLI includes them when it works with matching files. On versions with [`copilot instruction list --json`](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference), check `sourcePath` and `applyTo`. The listing verifies discovery. Use tests to check compliance.

When AndyCraft also generates the [shared file](shared.md) in `compact` mode, Copilot files contain a link to `AGENTS.md` and a short hint. Choose a standalone installation if your client can access only `.github/copilot-instructions.md`.

## Global instructions for Copilot CLI

```bash
andycraft bootstrap --ide copilot
```

The command updates a block in `$COPILOT_HOME/copilot-instructions.md`, which defaults to `~/.copilot/copilot-instructions.md`.
