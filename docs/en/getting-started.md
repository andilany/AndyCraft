# Getting started

[Русский](../ru/getting-started.md) | **English**

## Install

Open the root of the project you want to configure. Use Bash on Linux and WSL or Git Bash on Windows. Both x64 and ARM64 are supported.

```bash
curl -fsSL https://andycraft.andyforge.com/install | bash
```

This command sends the [installation script](https://andycraft.andyforge.com/install) directly to Bash. It uses `uv` and downloads Python 3.13 if needed. AndyCraft installs for your user account without `sudo`. With an interactive terminal available, the installer opens the menu in your current directory.

To install without launching the menu, use this command instead.

```bash
curl -fsSL https://andycraft.andyforge.com/install | bash -s -- --no-launch
```

### The andycraft command in Bash

New Bash sessions load the command path from your shell profile. The installer cannot change the environment of the current shell. If it cannot find `andycraft version`, run the command for your platform.

| Platform | Command path | For the current Bash session |
| --- | --- | --- |
| Linux and WSL | `$HOME/.local/bin/andycraft` | `export PATH="$HOME/.local/bin:$PATH"` |
| Windows, Git Bash | `$HOME/bin/andycraft` | `export PATH="$HOME/bin:$PATH"` |

### Install from source

With Python 3.13+ and `uv`, you can install from a local [AndyCraft checkout](https://github.com/andilany/AndyCraft). Run these commands from the root of that checkout.

```bash
uv tool install .
andycraft version
```

## Attach a project

To reopen the menu in English, run this command from the root of your project.

```bash
andycraft --lang en menu
```

The language flag applies to one session. Running `andycraft` alone opens the menu in Russian for first-time users. Use **Язык интерфейса / Language** to save your preference. See [keyboard and line controls](cli.md#menu-and-catalog).

If the project already contains `.ai-rules.toml`, the menu offers a [migration preview](../MIGRATION.md), continued use of the legacy paths or an exit. Files move only after confirmation. Skip `init` in that case.

For a new project, choose **Set up this project** or launch the wizard directly with `andycraft --lang en init`. Review the suggested rule groups, pick at least one of the [nine agents](configuration.md) and confirm the planned changes.

For automation, disable the wizard and specify a profile and agent.

```bash
andycraft init --no-interactive --profile fastapi-backend --ide cursor
```

New projects use [compact context](configuration.md) by default. Add `--context full` to include all selected modules. Repeat `--ide` to configure multiple agents.

```bash
andycraft init --profile fastapi-backend --ide cursor --ide claude
```

## Complete project.md

After a successful `init`, `.andycraft/project.md` is created with an incomplete status marker. Give your coding agent the prompt printed by the CLI. Use the menu to inspect local facts and generate a source marker for a verified requirement in your [project instructions](project-instructions.md).

Once you complete the file and remove the incomplete marker, run both commands.

```bash
andycraft sync
andycraft doctor
```

## Choose a topic

Read individual modules in the menu or pass an ID to `andycraft context`. To inspect the available topics and why they were selected, run both commands.

```bash
andycraft context
andycraft explain
```

After upgrading the CLI or changing `project.md`, repeat the sync and [checks](cli.md).

## Global rules

```bash
andycraft bootstrap
```

This optional command installs shared rules for Codex, Claude Code, GitHub Copilot and Gemini CLI. Use the menu to preview and confirm global changes. For Cursor and the [four agents sharing AGENTS.md](agents/shared.md), use project setup, for example `andycraft init --ide cursor`.
