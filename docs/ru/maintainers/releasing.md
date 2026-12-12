# Подготовка релиза

**Русский** | [English](../../en/maintainers/releasing.md)

`main` содержит стабильную версию, `dev` — версию в разработке. Историю изменений и текст GitHub Release ведём в `CHANGELOG.md`.

Для выпуска версии `X.Y.Z` проверьте четыре условия.

- `pyproject.toml` и `andycraft.__version__` содержат `X.Y.Z`.
- В `CHANGELOG.md` есть непустой раздел `## [X.Y.Z]`.
- Проверенные изменения из `dev` вошли в `main`.
- Тег `vX.Y.Z` указывает на проверенную вершину `main`.

До слияния в `main` проверьте локальный кандидат. Подставьте его версию вместо `X.Y.Z`.

```bash
uv sync --locked --group dev
uv audit --locked
uv run --locked python scripts/check_release.py --tag vX.Y.Z
uv run --locked ruff check src scripts/check_release.py scripts/smoke_wheel.py
uv run --locked mypy src/andycraft
uv run --locked bandit -q -r src
uv run --locked pytest -q
uv run --locked python -m compileall -q src
uv build
uv run --isolated --no-project --with dist/andycraft-X.Y.Z-py3-none-any.whl python scripts/smoke_wheel.py
```

`.github/workflows/ci.yml` проверяет pull request и обновления `main` и `dev` на Windows и Ubuntu с Python 3.13 и 3.14. Аудит зависимостей выполняется на Ubuntu с Python 3.13. CI не публикует сборки.

`check_release.py` сверяет имя пакета, команду, описание, адрес репозитория и лицензию MIT. `smoke_wheel.py` проверяет установленный пакет в двух временных каталогах. В новом проекте с `ai-app` и OpenCode он проверяет `compact`, выдачу модуля по запросу, формат фактов, синхронизацию, диагностику и сохранение `project.md` при удалении. В проекте с `.ai-rules.toml` он проверяет сохранение прежних путей при `sync`, отсутствие записи при `migrate --dry-run`, а затем переход через `migrate --yes` с сохранением режима `full` и пользовательского текста. Для этого запускать агента не требуется.

Отправка тега запускает `.github/workflows/release.yml`. После повторной проверки, сборки и теста wheel процесс создаёт или обновляет GitHub Release, извлекает описание из `CHANGELOG.md` и прикрепляет wheel и архив исходников. Публикация в PyPI в этот процесс не входит.
