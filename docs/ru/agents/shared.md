# Общий файл AGENTS.md

**Русский** | [English](../../en/agents/shared.md)

## Подключение проекта

При настройке можно выбрать одного или нескольких агентов. Эта команда подключит сразу четырёх агентов к новому проекту с профилем `ai-app`.

```bash
andycraft init --profile ai-app --ide opencode --ide junie --ide antigravity --ide devin
```

AndyCraft создаёт один блок в корневом `AGENTS.md`, даже если выбран ещё и [Codex](codex.md). Текст вне блока сохраняется. Список `ides` управляет генерацией файлов. Любой агент с поддержкой `AGENTS.md` может прочитать этот файл.

- `compact` по умолчанию в новых проектах встраивает короткое ядро, закреплённые модули и текст `.andycraft/project.md`. Пустое содержимое и неизменённый шаблон проекта пропускаются. Для остальных выбранных тем используйте `andycraft context`.
- `full` направляет агента к `.andycraft/generated.md` и `.andycraft/project.md`. Обычная ссылка в Markdown сама по себе не гарантирует загрузку файла.

После изменения инструкций выполните `andycraft sync` и проверьте содержимое `AGENTS.md` перед публикацией. [Бюджет](../configuration.md) рассчитывается отдельно для каждого выбранного агента.

## Как агенты читают инструкции

| Ключ | Поведение по умолчанию |
| --- | --- |
| `codex` | [OpenAI Codex](https://learn.chatgpt.com/docs/agent-configuration/agents-md) предпочитает `AGENTS.override.md` в той же папке. |
| `opencode` | [OpenCode](https://opencode.ai/docs/instructions) читает `CLAUDE.md`, только если в этой папке нет `AGENTS.md`. |
| `junie` | [JetBrains Junie](https://junie.jetbrains.com/docs/environment-variables.html) при наличии `.junie/AGENTS.md` читает только его. Если выбран `junie`, команда `andycraft doctor` предупредит об этом. |
| `antigravity` | [Google Antigravity](https://antigravity.google/docs/rules/) поддерживает `AGENTS.md` и `GEMINI.md`. Каждый файл правил ограничен 24 000 байтами. |
| `devin` | [Devin CLI](https://docs.devin.ai/cli/extensibility/rules) загружает `AGENTS.md` при каждом сеансе. |

## Глобальные правила

Из этих пяти агентов только Codex поддерживается командой [`andycraft bootstrap`](codex.md). Для остальных четырёх выберите агента в мастере или передайте `--ide` команде `andycraft init`.
