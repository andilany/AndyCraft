# GitHub Copilot

**Русский** | [English](../../en/agents/copilot.md)

## Подключение проекта

```bash
andycraft init --ide copilot
andycraft sync
```

При отдельной установке AndyCraft встраивает содержимое `.andycraft/project.md` в свой блок в `.github/copilot-instructions.md`. Редактируйте исходный файл и запускайте `andycraft sync`. Текст вне блока сохраняется.

Файлы `.github/instructions/andycraft/*.instructions.md` начинаются с [заголовка YAML](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-custom-instructions) с `applyTo: "**"`. В режиме `compact` в них попадают короткое ядро и модули из `always_modules`. Если часть правил доступна по запросу, ядро содержит подсказку к `andycraft context [MODULE]`. В режиме `full` файлы содержат все выбранные группы правил. Для старых проектов см. [порядок миграции](../../MIGRATION.md).

Поддержка [инструкций для отдельных путей](https://docs.github.com/en/copilot/reference/custom-instructions-support) зависит от клиента. Даже с шаблоном `**` Copilot CLI подключает их при работе с подходящими файлами. В версиях CLI с командой [`copilot instruction list --json`](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-command-reference) проверьте `sourcePath` и `applyTo`. Это подтверждает обнаружение файлов. Соблюдение требований проверяйте тестами.

Если в `compact` одновременно формируется [общий файл](shared.md), в файлах Copilot остаются только ссылка на `AGENTS.md` и краткая подсказка. Для клиента, которому доступен только `.github/copilot-instructions.md`, выберите отдельную установку.

## Глобальные инструкции для Copilot CLI

```bash
andycraft bootstrap --ide copilot
```

Команда обновляет блок в `$COPILOT_HOME/copilot-instructions.md`. Путь по умолчанию — `~/.copilot/copilot-instructions.md`.
