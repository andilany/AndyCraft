# Что агент видит в проекте

Проверка 15.12.2026 для Codex CLI 0.178.0-alpha.5 описана в [журнале приёмки](ACCEPTANCE.md). Вход инструкций, обнаружение навыка и его применение измеряются отдельно.

Срез на 12 декабря 2026 года. Сопоставлены официальные руководства и [генераторы AndyCraft](../../src/andycraft/adapters/). Это проверка форматов и границ интеграции. Версии клиентов, политики организации, каталог запуска и выбранный режим могут изменить набор загруженных инструкций. Отдельно проверяйте обнаружение файла, включение его текста в запрос и выполнение требования.

## Доставка контекста

[Список целей](../../src/andycraft/ides.py) определяет, что записывает [sync](../../src/andycraft/sync.py). Клиенты, которых не выбирали, тоже могут увидеть эти файлы. В таблице приведены пути для нового проекта. Для прежних имён действует [совместимость](../MIGRATION.md).

У семи целей общий формат [AGENTS.md](https://agents.md/). Для Zed есть отдельный маршрут при приоритете `.rules`. В обоих режимах источником проектных требований остаётся пользовательский `.andycraft/project.md`. AndyCraft пишет инструкции в корне выбранного проекта и в указанных ниже служебных каталогах. Вложенные инструкции команды остаются на месте. Их применение зависит от рабочей директории и загрузчика клиента.

- В `compact` блок `AGENTS.md` содержит сам текст проекта, краткое ядро и явно закреплённые модули. Прочие выбранные темы можно узнать через `andycraft context` и прочитать через `andycraft context MODULE` при наличии CLI. После изменения проекта обновите копию через `andycraft sync`.
- В `full` блок просит открыть `.andycraft/generated.md` со всеми выбранными модулями и `.andycraft/project.md`. Клиенту может не хватить разрешений, инструментов или контекста, чтобы последовать ссылке. Именно текст ссылки без содержимого файлов наблюдался в исходном варианте на Codex CLI 0.177.1. Подробности приведены в [аудите](BASELINE_AUDIT.md).

### Несколько агентов в одном проекте

При `andycraft init --profile custom --ide codex --ide claude --ide gemini --ide cursor --ide copilot --ide zed --ide antigravity` в режиме `compact` основной текст записывается один раз в `AGENTS.md`. Claude и Gemini импортируют этот файл. В нативных правилах Claude, Cursor и Copilot остаётся краткая подсказка на случай, когда клиент не получил общий файл. В `.github/copilot-instructions.md` помещается ссылка. Для Zed создаётся `.rules`, поскольку он прочитал бы только файл Copilot. Antigravity получает выбранные дополнительные темы через `model_decision`. Явные пользовательские строки импорта `@AGENTS.md` и `@./AGENTS.md` сохраняются.

Этот вариант рассчитан на клиенты, загружающие `AGENTS.md` или умеющие открыть его по ссылке. Для GitHub.com Chat с одним файлом репозитория и старых IDE проверьте доступность ссылки. Если полное содержимое обязательно в нативных файлах, выберите нужный агент отдельно. Режим `full` сохраняет прежнюю схему для совместимости. Настройки загрузчиков, глобальные инструкции, произвольные пользовательские импорты и сторонние файлы могут вносить повторы. AndyCraft их не удаляет.

В `andycraft explain --json` поля `files`, `bytes` и `estimated_tokens` описывают собственные файлы и явные импорты адаптера. Поле `shared_files` перечисляет дополнительные общие входы выбранных агентов, например `CLAUDE.md` и `GEMINI.md` для Copilot CLI. Для сравнения с бюджетом берите `total_bytes` и `total_estimated_tokens`, которые учитывают объединённый набор путей. Для `model_decision` в оценку начального контекста входит путь с описанием. Текст темы нужен только после выбора. UTF-8 байты и деление на четыре дают оценку, фактическое потребление зависит от токенизатора, условий активации и клиента.

### Файлы и условия загрузки

В таблице для нативных форматов показана самостоятельная установка. При наличии общего `AGENTS.md` в режиме `compact` действует описанная выше схема.

| Цель | Что пишет AndyCraft | Что реально делает клиент и где возможна потеря |
| --- | --- | --- |
| [Codex](https://learn.chatgpt.com/docs/agent-configuration/agents-md) · `codex` | Общий `AGENTS.md` | Глобальный уровень, затем путь от корня проекта к рабочему каталогу. По одному файлу на каталог, `AGENTS.override.md` приоритетнее. Стандартный предел `project_doc_max_bytes` равен 32 КиБ. Вложенный файл за пределами пути не входит в эту стартовую цепочку. |
| [OpenCode](https://opencode.ai/docs/instructions/) · `opencode` | Общий `AGENTS.md` | Собирает применимые файлы, в отсутствие `AGENTS.md` в каталоге использует `CLAUDE.md`. Вложенные инструкции обнаруживает при чтении. Автоматического разрешения противоречий нет. Добавление корневого файла может скрыть прежний `CLAUDE.md`. |
| [Cline](https://docs.cline.bot/customization/cline-rules) · `cline` | Общий `AGENTS.md` | Поддержка добавлена в [3.37.0](https://github.com/cline/cline/releases/tag/v3.37.0). В [этой реализации](https://github.com/cline/cline/pull/7437/files) корневой файл включает поиск вложенных инструкций, если пользователь не отключил их в Rules. Проверьте пересечения с `.clinerules/`, `.cline/rules/` и глобальным `~/.agents/AGENTS.md`. |
| [JetBrains Junie](https://junie.jetbrains.com/docs/environment-variables.html) · `junie` | Общий `AGENTS.md` | При стандартном поиске `.junie/AGENTS.md` заменяет остальные источники. [Doctor](../../src/andycraft/doctor.py) предупреждает об этом случае. Явные аргументы запуска и доверие к проекту надо проверять отдельно. |
| [Google Antigravity](https://antigravity.google/docs/rules/) · `antigravity` | Общий `AGENTS.md`, дополнительно `.agents/rules/andycraft-<id>.md` с YAML `trigger: model_decision` и описанием для выбранных тем по запросу | Суммирует глобальные правила `~/.gemini/` и `~/.gemini/config/`, файлы `AGENTS.md`, `GEMINI.md` и модульные правила от рабочей области до корня репозитория. Сканирование `.agents/rules/` плоское. Для подпапок требуется `rules.json`. Допустимы также `always_on`, `manual` и `glob`. Файл обрезается после 24 000 байт, а при превышении общей квоты 20 000 токенов крупные постоянные правила могут стать ссылками. `@file` даёт путь, `@` перед Markdown-ссылкой встраивает текст. |
| [Zed Agent](https://zed.dev/docs/ai/instructions) · `zed` | Общий `AGENTS.md` либо управляемый блок в `.rules` при наличии этого файла, файла Copilot или выборе `copilot` | Встроенный агент берёт первый файл из списка. Порядок начинается с `.rules`, `.cursorrules`, `.windsurfrules`, `.clinerules`, `.github/copilot-instructions.md`, `AGENT.md`, затем `AGENTS.md`. При конфликте с файлами других инструментов перед созданием `.rules` нужна ручная сверка. Проектные инструкции важнее `~/.config/zed/AGENTS.md` или `%APPDATA%\Zed\AGENTS.md`. Автоматическое раскрытие ссылок и фиксированный лимит для этого файла в руководстве не указаны. Внешние агенты работают по собственным правилам. |
| [Devin CLI](https://docs.devin.ai/cli/extensibility/rules) · `devin` | Общий `AGENTS.md` | Постоянный контекст складывается с личным `AGENTS.local.md` и глобальными правилами. Локальный файл другого участника нельзя учесть при сборке в CI. |
| [Claude Code](https://code.claude.com/docs/en/memory) · `claude` | `CLAUDE.md` импортирует `@.andycraft/project.md`. В `.claude/rules/andycraft/*.md` записаны группы | Политика организации, `~/.claude/CLAUDE.md`, проект, затем `CLAUDE.local.md`. Вложенные файлы и правила с `paths` загружаются при обращении. Для `CLAUDE.md` рекомендовано менее 200 строк, свыше 4 МиБ клиент пропустит файл. С [2.1.277](https://github.com/anthropics/claude-code/releases/tag/v2.1.277) возможен выбор `AGENTS.md`, до 2.1.281 поддержка зависела от сеанса. В стандартной конфигурации наличие проектного `CLAUDE.md` обычно отключает запасной вариант. |
| [Cursor](https://cursor.com/docs/context/rules) · `cursor` | `.cursor/rules/andycraft-*.mdc`, включая текст проекта. `alwaysApply: true` | Адрес ведёт на [Grok Build, Agents Window](https://docs.grok.com/build/agents-window/rules). Командные правила приоритетнее проектных, затем идут личные. `alwaysApply` включает весь файл независимо от `globs`. Для выборочной загрузки доступны описания, шаблоны, вызов вручную и вложенные `AGENTS.md`. Упоминание `@file` не встраивает текст. Рекомендация для правил — менее 500 строк. Terminal UI пропускает `.mdc`. |
| [GitHub Copilot](https://docs.github.com/en/copilot/reference/custom-instructions-support) · `copilot` | `.github/copilot-instructions.md` содержит текст проекта. Группы в `.github/instructions/andycraft/*.instructions.md` | [CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-custom-instructions) объединяет `~/.copilot/copilot-instructions.md`, инструкции репозитория и агентов по пути к файлу. Общего приоритета нет. CLI понимает относительные `@`-импорты в части форматов. YAML с `applyTo` должен открывать файл. Даже `"**"` требует работы с подходящим путём. Поддержка и лимиты в IDE, GitHub.com, cloud agent и review различаются. |
| [Gemini CLI](https://geminicli.com/docs/cli/gemini-md/) · `gemini` | `GEMINI.md` импортирует оба файла по `@./…` | После `~/.gemini/GEMINI.md` загружаются файлы рабочих каталогов и родителей. Вложенные файлы учитываются при обращении вплоть до доверенного корня. Имена настраиваются через `context.fileName`. Глубина [импортов](https://geminicli.com/docs/reference/memport/) по умолчанию равна пяти. С 18 июня 2026 года [пользовательский доступ Google One и бесплатный тариф перенесены в Antigravity](https://github.com/google-gemini/gemini-cli). |

[Глобальная настройка](../../src/andycraft/bootstrap.py) доступна только для Codex, Claude Code, Gemini CLI и Copilot CLI. Она меняет отдельный пользовательский слой. Комбинация с проектными файлами может повторить ядро. Размер `generated.md` сам по себе не измеряет итоговый запрос. При оценке учитывайте также копии, импорты, глобальные правила, описания навыков и то, какие источники клиент действительно выбрал.

### Другие клиенты, без отдельной цели CLI

- [Roo Code](https://roocodeinc.github.io/Roo-Code/features/custom-instructions/) поддерживал `.roo/rules/` и каталоги режима `.roo/rules-{modeSlug}/`. [Репозиторий](https://github.com/RooCodeInc/Roo-Code) архивирован 15 мая 2026 года. Для переноса понадобится точная версия клиента.
- Страница [Windsurf](https://docs.windsurf.com/windsurf/cascade/memories) теперь направляет к [Devin Local](https://docs.devin.ai/desktop/devin-local/customizations), который использует правила Devin CLI. Поддержка прежнего формата `.windsurf/rules/` из этого перенаправления не следует.
- [Aider](https://aider.chat/docs/usage/conventions.html) позволяет явно указать читаемый файл через `aider --read AGENTS.md`. AndyCraft не меняет конфигурацию запуска клиента.
- [Kiro](https://kiro.dev/docs/steering/) читает корневой `AGENTS.md`. Для условного контекста есть steering, для повторяемых задач — [Skills и Powers](https://kiro.dev/docs/skills/). [Hooks](https://kiro.dev/docs/hooks/) и [настройки доступа](https://kiro.dev/docs/cli/chat/configuration/) остаются в клиенте. Переносимость файла позволяет сначала проверить проект на этих клиентах без нового адаптера.

## Нативные расширения и разрешения

Здесь отражены возможности **клиента**, которыми AndyCraft не управляет. Наличие механизма хотя бы в одном клиенте провайдера не гарантирует его доступность на всех тарифах, в облаке или расширении IDE.

| Клиент | Навыки, инструменты и делегирование | Где искать расширения и как ограничивать действия |
| --- | --- | --- |
| Codex | [Skills](https://learn.chatgpt.com/docs/build-skills), MCP, хуки в поддерживаемом runtime, [субагенты](https://learn.chatgpt.com/docs/agent-configuration/subagents) | [Каталог ChatGPT и Codex, CLI `/plugins`](https://learn.chatgpt.com/docs/plugins). В IDE плагины недоступны. [Песочница и подтверждения](https://learn.chatgpt.com/docs/agent-approvals-security) действуют отдельно от инструкций. |
| Claude Code | Навыки, команды, агенты, хуки, MCP | [`claude-plugins-official` и командные каталоги](https://code.claude.com/docs/en/plugins/install). Правила [разрешений](https://code.claude.com/docs/en/permissions) и проверенные хуки могут остановить вызов инструмента. |
| Cursor / Grok Build | Встроенный формат объединяет правила, навыки, команды, агентов, хуки и MCP | [Marketplace](https://docs.grok.com/build/agents-window/plugins). Отдельно проверять [режим выполнения](https://docs.grok.com/build/agents-window/agent/security/run-modes) и границы песочницы. |
| Copilot CLI | Навыки и MCP, расширенный формат для агентов и хуков | [`awesome-copilot`](https://docs.github.com/en/copilot/concepts/customizations/plugins), [форматы плагинов](https://docs.github.com/en/copilot/reference/plugin-and-marketplace-reference) и [разрешения инструментов CLI](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference). |
| Gemini CLI | [Extensions](https://geminicli.com/docs/extensions/) объединяют команды, навыки, хуки, субагентов и MCP | [Policy engine](https://geminicli.com/docs/reference/policy-engine/) отдельно определяет, какие вызовы проходят, отклоняются или требуют согласования. |
| Antigravity | Версионируемые наборы правил, навыков, субагентов, MCP и хуков | [Marketplace Google и партнёров](https://antigravity.google/docs/plugins/). В удалённых сеансах возможен иной состав, например локальный stdio-сервер не переносится. [Разрешения](https://antigravity.google/docs/permissions/) проверяются в целевом окружении. |
| OpenCode | [Навыки](https://opencode.ai/docs/skills/), [MCP](https://opencode.ai/docs/mcp-servers/), [субагенты](https://opencode.ai/docs/agents/), [плагины с хуками](https://opencode.ai/docs/plugins/) | Схема [разрешений](https://opencode.ai/docs/permissions/) отличается в V1 и V2. Прямое копирование полей между версиями ненадёжно. |
| Junie | [Расширения](https://junie.jetbrains.com/docs/junie-cli-extensions.html) включают навыки, команды, инструкции, MCP, субагентов и хуки | `/extensions` открывает каталоги. [Доверие к проекту](https://junie.jetbrains.com/docs/junie-cli-configuration.html) влияет на загрузку локальной конфигурации. |
| Devin CLI | [Плагин](https://docs.devin.ai/cli/extensibility/plugins/overview) может включать правила, навыки, хуки, MCP и субагентов | Устанавливается целый плагин вместе с обязательными зависимостями. Перед установкой проверять транзитивный состав и [разрешения](https://docs.devin.ai/cli/reference/permissions). |

## C7/C12 · F1/F9, вложенные проекты Codex

Предварительное условие от 16.12.2026. Сравнить обычный doctor и сведения об именах из локального `skills/list` Codex 0.178.0-alpha.5. Граница — один cwd, два дочерних проекта web и api с отдельными манифестами minimal внутри общего тестового корня. Единственный синтетический навык ac-scope-probe, разные каталоги и описания. Случаи по порядку — web только в web, api при наличии только web, api с общей и соседней записью, web с общей и собственной, затем тот же web с отключённой общей и с обеими отключёнными. Гипотеза — 1, 0, 1, 2, 1, 0 включённых записей соответственно.

Бюджет — шесть запросов обнаружения, новый временный профиль на случай, 30 секунд на процесс, один поток. Нет запросов к модели, платных API, сетевых инструментов или кода навыка. Остановиться после шести случаев или при ошибке клиента. Сбой отделять от пустого списка. SHA-256 исходной локальной пробы `1ce587a7349a9bec23aa48d4e94880c8969b6f2ad7081118fe1f0595f2dae5d3`. Критерий диагностики — отметить все разные включённые пути одного имени, без предупреждений для соседей и отключённых записей. Сверять с наблюдением, сохранить несовпадения с гипотезой. Повторно использовать снимки для проверки без перезапуска клиента. Это не оценка выбора по запросу.

### Результат проверки

Шесть ответов без ошибок обнаружения. В таблице показаны только собственные записи с `scope=repo`. Системные записи входили в проверку дубликатов, их описания и локальные пути в журнал не переносились. Обычный doctor во всех случаях сообщил только `project_rules_incomplete` для нового проекта.

| cwd | В корне | В web | Клиент показал включённых | Дополнительный результат doctor |
|---|---|---|---:|---|
| web | отсутствует | вкл | 1 | codex_skills_checked |
| api | отсутствует | вкл | 0 | codex_skills_checked |
| api | вкл | вкл | 1 | codex_skills_checked |
| web | вкл | вкл | 2 | duplicate_codex_skill |
| web | выкл | вкл | 1 | codex_skills_checked |
| web | выкл | выкл | 0 | codex_skills_checked |

В четвёртом случае клиент вернул оба пути. Выбор победителя не наблюдался. Новая проверка на тех же ответах выявила 1/1 коллизию, ложных срабатываний 0/5, побайтовые снимки временных каталогов до и после doctor совпали. Результат ограничен одной версией Codex на Windows. Решение — оставить управление записями клиенту. Проверка не создаёт собственную схему навыков или настройки разрешений.

**Воспроизведение.** Для каждого случая использовать временные CODEX_HOME, HOME и USERPROFILE, чистое окружение без секретов, общий корень с пустым маркером каталога `.git` и проекты `web` и `api` с профилем minimal для Codex. Подложить в указанные места `.agents/skills/fixture-top/SKILL.md` и `.agents/skills/fixture-web/SKILL.md` с одинаковым полем name, разными описаниями и нейтральным телом. Для отключения добавить в config.toml временного профиля `[[skills.config]]` с абсолютным path файла и enabled=false. Запустить доверенный [Codex app-server](https://developers.openai.com/codex/app-server/) по stdio с отключёнными hooks, plugins, apps и web_search. После initialize и initialized отправить один запрос, заменив строку в cwds абсолютным путём к выбранной подпапке.

```json
{"id":1,"method":"skills/list","params":{"cwds":["<absolute cwd>"],"forceReload":true}}
```

Для [проверки](../../tests/test_codex_skills.py) достаточно сохранить локально соответствующее сообщение ответа либо его result, без потока событий. Не публиковать снимок. В выбранной подпапке выполнить `andycraft doctor --codex-skills PATH --json`. Сравнить с `andycraft doctor --json` при тех же файлах. По умолчанию лишних чтений нет. Свежесть, происхождение и содержимое файлов по путям из снимка AndyCraft не проверяет.

## Решения для AndyCraft

1. **Оставить установку расширений клиентам.** Для обмена описаниями брать [Agent Skills](https://agentskills.io/specification), для пакета навыков и MCP рассмотреть [Agent Plugins 1.0.0](https://agent-plugins.org/specification). Стандарт пакета не унифицирует исполнение хуков, правила подтверждения и стоимость контекста. Единый генератор разрешений рискует расширить права в другом клиенте.
2. **При импорте в будущем проверять источник до активации.** Нужны лицензия, точная ревизия и хэш, список файлов, зависимостей, адресов MCP и запускаемых команд. Показывать разницу при обновлении. Отдельно проверять доверие к инструкциям и разрешение на выполнение кода. Скрипты и фоновые хуки не запускать при диагностике.
3. **Держать проверяемые условия в CI.** Рекомендации можно запросить из каталога, соглашения проекта хранить в `project.md`. Проверку поведения поручать тестам и штатным линтерам. Для технического запрета записи или сетевого доступа нужен контроль в среде исполнения.
4. **Проверять путь от файла до модели отдельно.** В тестовой копии закрепить версии клиента и AndyCraft, зафиксировать режим, рабочий каталог и включённые источники. Выполнить `andycraft sync --check` и `andycraft doctor --json`. Затем проверить уникальную безопасную метку в списке инструкций или памяти клиента, в корне и в подпапке. Для Copilot CLI доступны [`copilot instruction list --json`](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference), для Gemini CLI — [`/memory show`](https://geminicli.com/docs/cli/gemini-md/), для Claude Code — [`/memory`](https://code.claude.com/docs/en/memory). Не сохранять сырой вывод с личными инструкциями. Если сеанс не запускался, отмечать проверку загрузки как невыполненную. Качество результата оценивается [отдельным экспериментом](../EVALUATION.md).
