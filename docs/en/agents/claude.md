# Claude Code

[Русский](../../ru/agents/claude.md) | **English**

## Project integration

AndyCraft writes persistent rule groups to the project’s Claude rules directory.

```text
.claude/rules/andycraft/*.md
```

The root `CLAUDE.md` imports `@.andycraft/project.md`. In [compact mode](../configuration.md), use `andycraft context` for selected modules outside the persistent set. In `full` mode the group files contain all selected modules.

If AndyCraft also generates the [shared file](shared.md) in `compact` mode, `CLAUDE.md` imports `@AGENTS.md` and `000-core.md` contains a short hint. Use `/memory` to check which instructions loaded.

```bash
andycraft init --ide claude
andycraft sync
```

AndyCraft removes stale native files only when they carry its ownership marker and leaves unrelated Claude rules untouched.

## Global bootstrap

```bash
andycraft bootstrap --ide claude
```

On first setup, AndyCraft writes the Universal Core to `~/.claude/rules/andycraft/000-core.md`. If an earlier version created `~/.claude/rules/airules/000-core.md` and the file still has its ownership marker, AndyCraft updates it in place.
