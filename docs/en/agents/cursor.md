# Cursor

[Русский](../../ru/agents/cursor.md) | **English**

## Project integration

AndyCraft writes native Cursor **Project Rules** to these files.

```text
.cursor/rules/andycraft-*.mdc
```

```bash
andycraft init --ide cursor
andycraft sync
```

Every `.mdc` starts with YAML frontmatter containing `alwaysApply: true`. The ownership marker follows the closing `---`. In [compact mode](../configuration.md), AndyCraft generates files for persistent rule groups. Retrieve other selected topics with `andycraft context`.

`andycraft-999-project.mdc` contains a copy of `.andycraft/project.md`. Edit the source and run `andycraft sync` after each change.

When AndyCraft also generates the [shared file](shared.md) in `compact` mode, it writes a single `andycraft-000-core.mdc` pointing to `AGENTS.md`. Check that your client can access it.

## Global bootstrap

AndyCraft configures Cursor rules at the project level only.

```bash
andycraft bootstrap --ide cursor
```

This command fails and suggests running `andycraft init --ide cursor` to configure the project.

## Legacy migration

The `andycraft sync` command deletes a legacy `.cursor/rules/engineering.mdc` file only if it carries a recognized [ownership marker](../../MIGRATION.md) at the start or after the YAML frontmatter. AndyCraft never creates new files with that legacy name.
