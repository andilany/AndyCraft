# AndyCraft

**Русский** | [English](README_EN.md) · [MIT License](LICENSE)

**Intelligence meets craftsmanship.**

AndyCraft — локальная утилита экосистемы AndyForge для команд, которые работают с несколькими AI-агентами. Запишите решения проекта один раз, проверьте, сколько текста получит каждый агент, и узнайте в CI, когда изменится источник важного требования.

Например, у сервиса есть правило начисления скидок, описанное в ADR. Его стоит держать рядом с проектными ограничениями. Рекомендации по миграциям понадобятся лишь при изменении схемы. В режиме `compact` они доступны по запросу.

## Установка

**Версия с реестром пока доступна из исходников.** Для Windows, Linux и macOS используйте [локальную установку](#установка-из-исходников) из этой рабочей копии. Сетевой установщик ниже относится к опубликованным релизам.

Откройте корень своего проекта в Bash на Linux или в Git Bash на Windows. Поддерживаются x64 и ARM64. В WSL используйте вариант для Linux.

```bash
curl -fsSL https://andycraft.andyforge.com/install | bash
```

[Установщик](https://andycraft.andyforge.com/install) использует `uv`, при необходимости загружает Python 3.13 и устанавливает AndyCraft для текущего пользователя без `sudo`. В интерактивном терминале откроется меню в текущем проекте. Для установки без запуска меню выполните эту команду вместо первой.

```bash
curl -fsSL https://andycraft.andyforge.com/install | bash -s -- --no-launch
```

Для следующих запусков используйте `andycraft`. Если текущая оболочка не находит команду, [добавьте каталог в PATH](docs/ru/getting-started.md#команда-andycraft-в-bash).

### Установка из исходников

При наличии Python 3.13+ и `uv` можно установить локальную версию из корня проверенной копии [репозитория AndyCraft](https://github.com/andilany/AndyCraft).

```bash
uv tool install .
andycraft version
```

Без установки можно проверить CLI командой `uv run --locked andycraft --help`. Для базовых функций не нужны API-ключи, аккаунт AndyForge или фоновый сервис.

### Переход на AndyCraft

Если в проекте есть `.ai-rules.toml`, запустите `andycraft`. Меню предложит посмотреть план перехода, оставить прежние пути или выйти. Перед записью нужно подтвердить план. Для запуска из командной строки используйте две команды.

```bash
andycraft migrate --dry-run
andycraft migrate
```

При переходе на `.andycraft.toml` сохраняются выбор агентов, режим и текст `project.md`. При отсутствии `context_mode` остаётся `full`. Если отложить перенос, `andycraft sync` продолжит работать со старыми путями. Замените команду `airules` в скриптах на `andycraft`. [Подготовка, проверки и восстановление](docs/MIGRATION.md).

## Быстрый старт

Откройте **проект, для которого настраиваете агента**. Запустите `andycraft`. Перемещайтесь стрелками, отмечайте варианты пробелом, подтверждайте выбор клавишей Enter. Esc возвращает на шаг назад или отменяет мастер. В **Настройках проекта** можно менять агентов, режим, лимит и закреплённые модули. Для меню на английском выполните `andycraft --lang en`. [Все клавиши и команды](docs/ru/cli.md).

Если вы уже выбрали профиль и агентов, укажите их явно.

```bash
andycraft init --profile fastapi-backend --ide codex --ide claude --dry-run
andycraft init --profile fastapi-backend --ide codex --ide claude
andycraft facts
```

1. Сверьте найденные признаки стека, проверок и документации. Если готовый профиль не подходит, при первой настройке можно выбрать `custom`.
2. Заполните `.andycraft/project.md`. Укажите важные границы компонентов, бизнес-условия, команды проверки и действия, требующие согласования. Удалите маркер незавершённой настройки после проверки текста.
3. При необходимости выполните `andycraft facts --source docs/adr/discounts.md` с путём к вашему документу. Поместите полученный комментарий под соответствующим требованием на отдельной строке. При изменении файла `doctor` попросит сверить решение.
4. Выполните `andycraft sync` и проверьте изменения. **Не помещайте секреты в инструкции.** Текст проекта может попасть в отслеживаемые Git файлы агентов, даже если исходный файл исключён из Git.

## Реестр и обновления

Для нового проекта без известного стека подойдёт `minimal`. Для существующего проекта сначала посмотрите `andycraft detect --json`. Если уже есть манифест, начните с `andycraft diff`. Проекты со старым именем переносятся через `migrate`.

```bash
andycraft registry validate
andycraft init --profile backend --extra-profile production --ide codex --ide claude --ide zed --model gpt-6.3-astra
andycraft rules search --tag astra
andycraft rules info behavior.independent-judgment
andycraft rules explain behavior.independent-judgment
andycraft update --check --json
andycraft diff
andycraft update
```

Для общих инструкций режим `compact` использует один текст и нативные импорты или ссылки. Три [рекомендации OpenAI](docs/research/REGISTRY_AUDIT.md) включаются только явно. Например, `andycraft rules enable behavior.progress-updates --dry-run` покажет изменение. Период задаёт `progress_seconds`. Команда `rules pin ID VERSION` фиксирует версию независимо от способа выдачи.

Файл `.andycraft/rules.lock.json` хранит версии, источники и суммы управляемых частей. Храните его рядом с манифестом. Последнюю применённую правку можно просмотреть через `andycraft rollback --dry-run` и вернуть через `andycraft rollback`. Локальный `.andycraft/rollback.json` может содержать предыдущие инструкции и настройки. Исключите его из публикации.

Если процесс прервался во время записи, дождитесь остановки других команд и проверьте `andycraft doctor`. При сообщении `interrupted_transaction` запустите `andycraft recover --dry-run`, сверьте пути и выполните `andycraft recover`. Временный журнал `.andycraft-transaction.json` остаётся локальным. [Порядок восстановления](docs/REGISTRY.md#восстановить-прерванную-запись).

[Инструкции по работе с реестром](docs/REGISTRY.md) · [Источники и проверка изменений](docs/REGISTRY_SOURCES.md) · [Аудит](docs/research/REGISTRY_AUDIT.md)

## Основные команды

| Задача | Команда |
|---|---|
| Узнать, что включено постоянно и по какой причине | `andycraft explain` |
| Посмотреть размеры файлов по агентам | `andycraft explain --json` |
| Найти выбранную тему и прочитать только её | `andycraft context` · `andycraft context backend.fastapi` |
| Найти и добавить правило в набор проекта | `andycraft catalog ml` · `andycraft add ml.evaluations` |
| Проверить обновление или сменить выбор | `andycraft sync --dry-run` · `andycraft reconfigure` |
| Удалить управляемые файлы, сохранив `project.md` | `andycraft uninstall` |

Новые проекты получают `compact`. Для полной выдачи выберите `init --context full`. В корне `.andycraft.toml` поле `always_modules` закрепляет отдельные модули, а `max_context_bytes` задаёт бюджет в байтах для каждого агента. [Подробнее о настройке](docs/ru/configuration.md).

## Проверка в CI

```bash
andycraft sync --check
andycraft doctor --strict --json
```

Команды ничего не записывают. Первая обнаруживает расхождения с планом генерации, вторая проверяет состояние проекта, источники и бюджет. Сохраните действующие проверки кода, тесты бизнес-условий и ограничения доступа. AndyCraft не запускает найденные команды, не устанавливает хуки и не подтверждает, что агент выполнил инструкции.

## Агенты и документация

[Codex](docs/ru/agents/codex.md), OpenCode, Cline, Zed, JetBrains Junie, Google Antigravity и Devin CLI используют [общий AGENTS.md](docs/ru/agents/shared.md). Для [Claude Code](docs/ru/agents/claude.md), [Cursor](docs/ru/agents/cursor.md), [GitHub Copilot](docs/ru/agents/copilot.md) и [Gemini CLI](docs/ru/agents/gemini.md) есть отдельные форматы. [Матрица совместимости](docs/research/HARNESSES.md) описывает, как клиенты загружают файлы. Глобальный `bootstrap` необязателен.

- [Начало работы](docs/ru/getting-started.md) · [Инструкции проекта](docs/ru/project-instructions.md) · [CLI](docs/ru/cli.md)
- [Концепция](docs/PRODUCT_VISION.md) · [Архитектура](docs/ARCHITECTURE.md) · [План развития](docs/ROADMAP.md)
- [Аудит и измерения](docs/research/BASELINE_AUDIT.md) · [Альтернативы](docs/research/COMPETITIVE_ANALYSIS.md) · [Исследования](docs/research/MODEL_GUIDANCE_RESEARCH.md) · [Пилот A–D](docs/EVALUATION.md)

Размеры файлов измерены локально. Влияние на качество решений, стоимость и время работы моделей ещё предстоит проверить.
