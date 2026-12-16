# Cursor

**Русский** | [English](../../en/agents/cursor.md)

## Project integration

AndyCraft записывает правила Cursor в файлы **Project Rules**.

```text
.cursor/rules/andycraft-*.mdc
```

```bash
andycraft init --ide cursor
andycraft sync
```

Каждый `.mdc` начинается с YAML-заголовка с `alwaysApply: true`. Служебная метка находится после закрывающего `---`. В [компактном режиме](../configuration.md) отдельные файлы формируются для групп постоянных правил. Остальные выбранные темы можно запросить через `andycraft context`.

`andycraft-999-project.mdc` содержит копию `.andycraft/project.md`. Правьте исходный файл и выполняйте `andycraft sync` после изменений.

Если в `compact` одновременно формируется [общий файл](shared.md), AndyCraft создаёт один `andycraft-000-core.mdc` с указанием на `AGENTS.md`. Проверьте, что клиент видит общий файл.

## Global bootstrap

AndyCraft настраивает правила Cursor только на уровне проекта.

```bash
andycraft bootstrap --ide cursor
```

Эта команда завершается ошибкой и предлагает подключить Cursor командой `andycraft init --ide cursor`.

## Legacy migration

Команда `andycraft sync` удаляет старый `.cursor/rules/engineering.mdc`, только если в начале файла или после YAML-заголовка есть [метка владельца](../../MIGRATION.md). Новые файлы с таким именем AndyCraft не создаёт.
