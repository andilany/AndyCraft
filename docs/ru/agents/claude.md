# Claude Code

**Русский** | [English](../../en/agents/claude.md)

## Project integration

AndyCraft записывает группы постоянных правил Claude в файлы проекта.

```text
.claude/rules/andycraft/*.md
```

Корневой `CLAUDE.md` импортирует `@.andycraft/project.md`. В [режиме `compact`](../configuration.md) тематические модули, которые не входят в постоянную часть, доступны через `andycraft context`. В режиме `full` правила всех выбранных модулей попадают в файлы групп.

Если в `compact` одновременно формируется [общий файл](shared.md), `CLAUDE.md` импортирует `@AGENTS.md`, а в `000-core.md` остаётся краткая подсказка. Проверьте загруженные инструкции через `/memory`.

```bash
andycraft init --ide claude
andycraft sync
```

AndyCraft удаляет устаревшие файлы только при наличии своей служебной метки. Другие правила Claude остаются без изменений.

## Global bootstrap

```bash
andycraft bootstrap --ide claude
```

При первой настройке AndyCraft записывает Universal Core в `~/.claude/rules/andycraft/000-core.md`. Если прежняя версия уже создала `~/.claude/rules/airules/000-core.md` и в нём осталась метка владельца, AndyCraft обновит этот файл на месте.
