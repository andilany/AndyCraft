# Gemini CLI

[Русский](../../ru/agents/gemini.md) | **English**

## Project integration

For Gemini, AndyCraft adds imports for `@./.andycraft/generated.md` and `@./.andycraft/project.md` to the root `GEMINI.md`. The [context mode](../configuration.md) determines the snapshot contents. In `compact` mode, retrieve other selected topics with `andycraft context`.

```bash
andycraft init --ide gemini
andycraft sync
```

AndyCraft updates only its managed block and preserves all other text.

## Global bootstrap

```bash
andycraft bootstrap --ide gemini
```

The Universal Core is written to `~/.gemini/GEMINI.md` as a managed block.
