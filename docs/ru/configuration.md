# Конфигурация

**Русский** | [English](../en/configuration.md)

## `.andycraft.toml`

Манифест определяет, какие правила получат агенты. Выбор технологий в нём не меняет стек приложения.

Чтобы изменить только режим контекста, лимит, закреплённые модули или состав агентов, откройте **Настройки проекта** в [меню AndyCraft](cli.md#меню-и-каталог). Просмотрите план перед подтверждением. Остальные настройки проекта сохранятся. После ручной правки TOML проверьте `andycraft sync --dry-run` и примените изменения через `andycraft sync`.

В [проектах со старыми путями](../MIGRATION.md) действуют те же поля в `.ai-rules.toml`. Секция `[language]` описывает языки программирования. Язык интерфейса хранится в настройках пользователя.

Основные поля манифеста

- `version` — версия схемы манифеста
- `profile` — основной профиль
- `rules_version` — версия набора правил
- `ides` — упорядоченный список агентов проекта
- `extra_profiles` — дополнительные профили
- `include_modules` и `exclude_modules` — модули для явного включения и исключения
- `language`, `backend`, `data`, `messaging`, `security`, `frontend`, `ml`, `infrastructure` — секции с настройками технологий

Пример настройки проекта на FastAPI с PostgreSQL и Docker

```toml
version = 1
profile = "custom"
rules_version = "0.4.0"
ides = ["cursor", "claude"]
context_mode = "compact"
always_modules = ["backend.fastapi"]
max_context_bytes = 16384

[language]
python = true

[backend]
fastapi = true

[data]
postgresql = true

[infrastructure]
docker = true
```

## Постоянный контекст и лимит

Добавляйте эти поля в корень TOML до первой секции. Число байтов в примере условное. Подберите лимит по [отчёту `andycraft explain --json`](cli.md).

- `context_mode = "compact"` — стандартный режим нового `andycraft init`. Из выбранных модулей постоянно доступны `core.agent-behavior`, `core.external-actions`, `core.verification`, `security.baseline`, `security.secrets` и `quality.anti-cheating`. Первые два обязательны. Другие выбранные темы можно получить через `andycraft context`.
- `always_modules` дополнительно включает перечисленные модули в постоянный набор. Простое добавление через `include_modules` или `andycraft add` не закрепляет тему. `exclude_modules` имеет приоритет над `include_modules`, но не может содержать обязательный или закреплённый модуль.
- `context_mode = "full"` включает все выбранные модули целиком. Если поле отсутствует, действует `full`, в том числе при [обновлении существующего проекта](../MIGRATION.md).
- `max_context_bytes` — необязательное положительное целое число, единый предел для каждого агента по отдельности. Превышение вызывает предупреждение `context_over_budget` при проверке `doctor`. Текст автоматически не обрезается. Чтобы снять лимит, в меню **Лимит в байтах** введите `0` или удалите поле из TOML.

Дополнительные поля `selection_mode`, `max_context_tokens`, `models`, `scopes`, `progress_seconds` и `[pins]` описаны в [руководстве по реестру](../REGISTRY.md).

## Профили

Общие профили `minimal`, `backend`, `frontend`, `fullstack`, `devops`, `ml-ai`, `security-sensitive`, `production` можно комбинировать через `extra_profiles`.

Мастер начинает с минимального профиля `custom`. Выбор серверного фреймворка сам по себе не подключает PostgreSQL, Redis, Docker или Keycloak.

Готовые профили включают `python-backend`, `fastapi-backend`, `django-backend`, `frontend-nextjs`, `ml-gpu-service` и `fullstack-python`.

Профиль `ai-app` добавляет к `custom` правила интеграции с моделями, работы с инструментами агентов и MCP, оценки качества моделей и агентов. Он не зависит от языка проекта.

`andycraft detect` ищет поддерживаемые SDK в `pyproject.toml`, `requirements.txt` и `package.json`, например `openai`, `anthropic` и `@modelcontextprotocol/sdk`. Если найден SDK, команда предлагает `ai-app` как дополнительный профиль к обнаруженному стеку или как основной, если другой профиль подобрать не удалось. В мастере модули можно выбирать отдельно.

## Выбор агентов

Доступны одиннадцать ключей. При запуске `init` без мастера и без `--ide` действуют прежние пять — `codex`, `claude`, `cursor`, `copilot`, `gemini`. Такой же набор применяется к старым манифестам без `ides`.

Дополнительно можно выбрать `opencode`, `junie`, `antigravity`, `zed`, `cline` и `devin`. Они используют [общий файл AGENTS.md](agents/shared.md) вместе с Codex.

`andycraft init --ide cursor --ide claude` сохраняет только выбранных агентов. Команда `andycraft sync` использует этот список. Команда `andycraft sync --ide gemini` меняет выбор лишь для текущего запуска. Пустой список `ides = []` недопустим.

## Файлы проекта

Храните `.andycraft.toml` и `.andycraft/project.md` обычными файлами внутри проекта. Символические ссылки и перенаправление через NTFS junction отклоняются. Не помещайте секреты в инструкции, поскольку Cursor и Copilot получают копию текста проекта, а в режиме `compact` копия также попадает в общий `AGENTS.md` при выборе соответствующего агента. Перед записью проверяются все пути в плане. Замена каждого файла атомарна. При ошибке AndyCraft пытается вернуть изменённые файлы в обратном порядке. Аварийное завершение процесса или одновременная правка могут потребовать восстановления из копии.

- `.andycraft/generated.md` — автоматически собранные правила
- `.andycraft/project.md` — инструкции проекта, которыми управляет команда
- Файлы адаптеров — инструкции в формате выбранных агентов

Явные запросы пользователя и инструкции проекта имеют приоритет над общими рекомендациями.
