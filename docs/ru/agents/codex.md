# OpenAI Codex

**Русский** | [English](../../en/agents/codex.md)

## Project integration

Для Codex AndyCraft обновляет [общий блок `AGENTS.md`](shared.md). В режиме `compact` в нём находятся инструкции проекта и короткое ядро. Режим `full` сохраняет ссылки на снимок правил и проектный файл.

```bash
andycraft init --ide codex
andycraft sync
```

После правки `project.md` повторите `andycraft sync`. При наличии корневого `AGENTS.override.md` команда `andycraft doctor` предупредит, что Codex может пропустить `AGENTS.md`. Проверьте, какой файл нужен этому проекту.

## Global bootstrap

```bash
andycraft bootstrap --ide codex
```

AndyCraft обновляет `$CODEX_HOME/AGENTS.md` или `~/.codex/AGENTS.md`, если переменная не задана.
