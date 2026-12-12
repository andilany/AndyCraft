"""Project menu views. Commands and their write confirmations live in cli.py."""

from pathlib import Path

import typer

from andycraft.bootstrap import BOOTSTRAP_IDES
from andycraft.errors import AndyCraftError
from andycraft.explain import project_selection
from andycraft.ides import normalize_ides
from andycraft.manifest import load_manifest
from andycraft.models import ContextMode, ProjectManifest
from andycraft.precedence import COMPACT_CORE
from andycraft.project import LEGACY, ProjectPaths
from andycraft.rules import load_rules
from andycraft.terminal import ask, save_language, select, set_language, tr
from andycraft.wizard import IDE_CHOICES, Choice, prompt_multiselect


def offer_upgrade(root: Path) -> str:
    return select(
        tr("Обновить проект до AndyCraft?", "Upgrade this project to AndyCraft?"),
        {
            "migrate": tr("Посмотреть план перехода", "Review the migration plan"),
            "skip": tr("Оставить текущий формат", "Keep the current layout"),
        },
        status=f".ai-rules.toml → .andycraft.toml   ·   andycraft migrate   ·   {root}",
        back=tr("Выход", "Exit"),
    )


def home_choice(paths: ProjectPaths, *, initialized: bool) -> str:
    status = tr("Новый проект", "New project")
    if initialized:
        status = tr("Настроен", "Configured")
        try:
            manifest = load_manifest(paths.manifest)
            profiles = ", ".join([manifest.profile, *manifest.extra_profiles])
            agents = ", ".join(normalize_ides(manifest.ides, default_all=True))
            status += f"  ·  {profiles}  ·  {manifest.context_mode}  ·  {agents}"
        except AndyCraftError as exc:
            typer.echo(f"Error: {exc}", err=True)
            status = tr("Ошибка настроек", "Configuration error")
    actions = (
        {
            "doctor": tr("Проверить проект", "Check project health"),
            "sync": tr("Обновить правила", "Sync rules"),
            "catalog": tr("Добавить правила", "Search catalog and add rules"),
            "context": tr("Читать правила", "Read a topic"),
            "explain": tr("Разобрать контекст", "Explain active rules"),
            "settings": tr("Настройки проекта", "Project settings"),
            "prompt": tr("Запрос для агента", "Project setup prompt"),
        }
        if initialized
        else {
            "init": tr("Настроить проект", "Set up this project"),
            "detect": tr("Определить стек", "Detect project stack"),
            "catalog": tr("Открыть каталог", "Browse catalog"),
        }
    )
    if initialized:
        actions["detect"] = tr("Определить стек", "Detect project stack")
        if paths.layout == LEGACY:
            status = ".ai-rules.toml  ·  " + status
            actions["migrate"] = tr("Перейти на AndyCraft", "Migrate to AndyCraft")
    actions.update(
        {
            "facts": tr("Проверить факты", "Inspect local facts"),
            "source": tr("Метка источника", "Create a source marker"),
            "bootstrap": tr("Глобальные правила", "Global rules"),
            "language": "Язык интерфейса / Language",
        }
    )
    if initialized:
        actions["reconfigure"] = tr("Настроить заново", "Reconfigure project")
        actions["uninstall"] = tr("Удалить из проекта", "Remove from project")
    details = {
        "init": tr("Выбор технологий и агентов", "Choose technologies and agents"),
        "doctor": tr("Ошибки, пропуски и расхождения", "Find errors, gaps and drift"),
        "sync": tr("Сначала показать изменения", "Preview file changes first"),
        "catalog": tr("Поиск по названию или ID", "Search by name or ID"),
        "context": tr("Открыть один активный модуль", "Open one selected module"),
        "explain": tr("Источники и размер по агентам", "Sources and size by agent"),
        "settings": tr("Агенты, режим, лимит и модули", "Agents, mode, budget and pins"),
        "detect": tr("Подобрать профили", "Suggest profiles"),
        "facts": tr("Локальные данные проекта", "Review project evidence"),
        "source": tr("Путь и контрольная сумма", "File path and checksum"),
        "prompt": tr("Заполнение project.md", "Help completing project.md"),
        "migrate": "andycraft migrate",
        "bootstrap": tr("Файлы в профиле пользователя", "User-level agent files"),
        "language": "Русский / English",
        "reconfigure": tr("Заменить текущие настройки", "Replace configuration"),
        "uninstall": tr("Сохранить project.md", "Keep project.md"),
    }
    return select(str(paths.root), actions, home=True, status=status, details=details)


def choose_language() -> None:
    language = select("Язык интерфейса / Language", {"ru": "Русский", "en": "English"})
    if language != "q":
        save_language(language)
        set_language(language)


def choose_context(paths: ProjectPaths) -> str:
    _, effective = project_selection(paths)
    topics = {rule.id: rule.title for rule in (*effective.rules, *effective.on_demand)}
    return select(
        tr("Активные модули", "Selected modules"), {key: key for key in topics}, details=topics
    )


def choose_global_agents() -> list[str]:
    return list(
        prompt_multiselect(
            tr("Глобальные правила для агентов", "User-level rules for agents"),
            tuple(item for item in IDE_CHOICES if item.key in BOOTSTRAP_IDES),
            require_one=True,
        )
    )


def edit_setting(manifest: ProjectManifest) -> str:
    agents = normalize_ides(manifest.ides, default_all=True)
    budget = str(manifest.max_context_bytes or tr("без лимита", "unlimited"))
    choice = select(
        tr("Настройки проекта", "Project settings"),
        {
            "agents": tr("Агенты", "Agents"),
            "mode": tr("Режим контекста", "Context mode"),
            "budget": tr("Лимит в байтах", "Byte budget"),
            "pins": tr("Закрепить модули", "Pin modules"),
        },
        status=f"{manifest.context_mode}  ·  {budget}  ·  {', '.join(agents)}",
        details={
            "agents": ", ".join(agents),
            "mode": manifest.context_mode,
            "budget": budget,
            "pins": ", ".join(manifest.always_modules) or "—",
        },
    )
    if choice == "agents":
        manifest.ides = list(
            prompt_multiselect(
                tr("Агенты проекта", "Project agents"),
                IDE_CHOICES,
                require_one=True,
                defaults=tuple(i for i, item in enumerate(IDE_CHOICES) if item.key in agents),
            )
        )
    elif choice == "mode":
        mode = select(
            tr("Режим контекста", "Context mode"),
            {
                "compact": tr("compact · подробности по запросу", "compact · details on demand"),
                "full": tr("full · все выбранные правила", "full · include all selected rules"),
            },
        )
        if mode == "q":
            return "back"
        manifest.context_mode = ContextMode(mode)
    elif choice == "budget":
        while True:
            raw = ask(
                tr("Лимит в байтах (0 отключает)", "Byte budget (0 disables)"),
                default=str(manifest.max_context_bytes or 0),
            )
            if raw.isdecimal() and len(raw) <= 18:
                manifest.max_context_bytes = int(raw) or None
                break
            typer.echo(tr("Введите 0 или положительное число.", "Enter zero or a positive number."))
    elif choice == "pins":
        choices = tuple(
            Choice(key, key)
            for key in sorted(load_rules())
            if key not in manifest.exclude_modules
            and (key not in COMPACT_CORE or key in manifest.always_modules)
        )
        manifest.always_modules = list(
            prompt_multiselect(
                tr("Всегда включать в контекст", "Always include in context"),
                choices,
                defaults=tuple(
                    i for i, item in enumerate(choices) if item.key in manifest.always_modules
                ),
            )
        )
    return choice
