# Gemini CLI

**Русский** | [English](../../en/agents/gemini.md)

## Project integration

Для Gemini AndyCraft добавляет в корневой `GEMINI.md` импорты `@./.andycraft/generated.md` и `@./.andycraft/project.md`. [Режим контекста](../configuration.md) определяет содержимое снимка. В режиме `compact` остальные выбранные темы доступны через `andycraft context`.

```bash
andycraft init --ide gemini
andycraft sync
```

AndyCraft обновляет только свой блок и сохраняет остальной текст.

## Global bootstrap

```bash
andycraft bootstrap --ide gemini
```

AndyCraft записывает Universal Core в управляемый блок файла `~/.gemini/GEMINI.md`.
