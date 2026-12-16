# Общий файл AGENTS.md

**Русский** | [English](../../en/agents/shared.md)

## Подключение проекта

При настройке можно выбрать одного или нескольких агентов. Эта команда подключит сразу пять агентов к новому проекту с профилем `ai-app`.

```bash
andycraft init --profile ai-app --ide opencode --ide junie --ide antigravity --ide devin --ide zed
```

AndyCraft создаёт один блок в корневом `AGENTS.md`, даже если выбран ещё и [Codex](codex.md). Текст вне блока сохраняется. Список `ides` управляет генерацией файлов. Любой агент с поддержкой `AGENTS.md` может прочитать этот файл.

- `compact` по умолчанию в новых проектах встраивает короткое ядро, закреплённые модули и текст `.andycraft/project.md`. Пустое содержимое и неизменённый шаблон проекта пропускаются. Для остальных выбранных тем используйте `andycraft context`.
- `full` направляет агента к `.andycraft/generated.md` и `.andycraft/project.md`. Обычная ссылка в Markdown сама по себе не гарантирует загрузку файла.

После изменения инструкций выполните `andycraft sync` и проверьте содержимое `AGENTS.md` перед публикацией. [Бюджет](../configuration.md) рассчитывается отдельно для каждого выбранного агента.

Если при совместной установке в `compact` AndyCraft заполняет `AGENTS.md`, Claude и Gemini импортируют этот файл. Cursor и Copilot получают короткие ссылки. Для клиентов, не умеющих читать `AGENTS.md`, выберите отдельную нативную установку. Сверьте [приоритеты и ограничения](../../research/HARNESSES.md) с версией клиента.

## Как агенты читают инструкции

| Ключ | Поведение по умолчанию |
| --- | --- |
| `codex` | [OpenAI Codex](https://learn.chatgpt.com/docs/agent-configuration/agents-md) предпочитает `AGENTS.override.md` в той же папке. |
| `opencode` | [OpenCode](https://opencode.ai/docs/instructions) читает `CLAUDE.md`, только если в этой папке нет `AGENTS.md`. |
| `junie` | [JetBrains Junie](https://junie.jetbrains.com/docs/environment-variables.html) при наличии `.junie/AGENTS.md` читает только его. Если выбран `junie`, команда `andycraft doctor` предупредит об этом. |
| `antigravity` | [Google Antigravity](https://antigravity.google/docs/rules/) поддерживает `AGENTS.md` и `GEMINI.md`. Дополнительные темы в `.agents/rules/andycraft-*.md` имеют `trigger: model_decision`. Лимит файла равен 24 000 байт. |
| `zed` | [Zed Agent](https://zed.dev/docs/ai/instructions) загружает первый подходящий файл. При наличии `.rules` или файла Copilot, а также при выборе `copilot` AndyCraft размещает управляемый блок для Zed в `.rules`. При конфликте с другими инструментами проверьте их инструкции до создания `.rules`. |
| `devin` | [Devin CLI](https://docs.devin.ai/cli/extensibility/rules) загружает `AGENTS.md` при каждом сеансе. |
| `cline` | [Cline](https://docs.cline.bot/customization/cline-rules) обнаруживает `AGENTS.md` с версии 3.37.0. Проверьте переключатель в Rules и совместимость с правилами в `.clinerules/` и `.cline/rules/`. |

## Глобальные правила

Среди этих агентов только Codex поддерживается командой [`andycraft bootstrap`](codex.md). Для остальных выберите агента в мастере или передайте `--ide` команде `andycraft init`.
