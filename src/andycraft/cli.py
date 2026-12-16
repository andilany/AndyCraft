from __future__ import annotations

import json
import os
from collections.abc import Callable
from dataclasses import asdict
from enum import StrEnum
from functools import partial
from pathlib import Path
from typing import Annotated

import typer

from andycraft import __version__, menus, terminal, updates
from andycraft.bootstrap import BootstrapResult
from andycraft.bootstrap import bootstrap as bootstrap_global
from andycraft.catalog import catalog_entries
from andycraft.detection import build_project_profile, detect_project, render_detection_report
from andycraft.doctor import doctor_project
from andycraft.errors import AndyCraftError, ConfigurationError, SafetyError
from andycraft.explain import explain_project, selected_context
from andycraft.facts import discover_facts, source_marker
from andycraft.filesystem import read_project_input
from andycraft.ides import normalize_ides
from andycraft.lifecycle import configure_project, detected_manifest, uninstall_project
from andycraft.manifest import load_manifest
from andycraft.migration import prepare_migration
from andycraft.models import ContextMode, DoctorFinding, ProjectManifest, SelectionMode, SyncResult
from andycraft.profiles import load_profiles
from andycraft.project import CURRENT, LEGACY, ProjectPaths, find_project_root
from andycraft.project_instructions import project_onboarding_prompt
from andycraft.registry_cli import handle_errors, registry_app, rules_app
from andycraft.sync import add_selection, init_project, sync_project
from andycraft.terminal import interactive_terminal, select, tr
from andycraft.wizard import render_selection_summary, run_wizard

app = typer.Typer(name="andycraft", invoke_without_command=True)
app.add_typer(registry_app, name="registry")
app.add_typer(rules_app, name="rules")
app.command()(updates.update)
app.command()(updates.diff)
app.command()(updates.rollback)
app.command()(updates.recover)
IdeOption = Annotated[list[str] | None, typer.Option("--ide", help="Agent ID. Repeat to combine.")]
InteractiveOption = Annotated[
    bool | None, typer.Option("--interactive/--no-interactive", help="Use the setup wizard.")
]
DryRun = Annotated[bool, typer.Option("--dry-run", help="Preview without writing files.")]
Yes = Annotated[bool, typer.Option("--yes", "-y", help="Skip confirmation prompts.")]
JsonOutput = Annotated[bool, typer.Option("--json", help="Print machine-readable JSON.")]


class Language(StrEnum):
    RU = "ru"
    EN = "en"


def _legacy_hint(root: Path) -> None:
    if (root / LEGACY.manifest).is_file() and not (root / CURRENT.manifest).exists():
        typer.echo(
            tr(
                "Найден .ai-rules.toml. Проверьте план перехода командой ",
                "Found .ai-rules.toml. Preview the upgrade with ",
            )
            + "andycraft migrate --dry-run",
            err=True,
        )


@app.callback()
def main(
    ctx: typer.Context,
    lang: Annotated[
        Language | None, typer.Option("--lang", help="Menu language for this run.")
    ] = None,
    show_version: Annotated[
        bool, typer.Option("--version", help="Show the installed version.")
    ] = False,
) -> None:
    """AndyCraft manages project context and checks guidance for AI coding agents."""
    if show_version:
        version()
        raise typer.Exit()
    if lang is None and interactive_terminal():
        try:
            lang = Language(terminal.saved_language())
        except (AndyCraftError, OSError, UnicodeError) as exc:
            typer.echo(f"WARN: {exc}", err=True)
            lang = Language.RU
    terminal.set_language(lang or Language.EN)
    ctx.call_on_close(lambda: terminal.set_language("en"))
    if ctx.invoked_subcommand is None:
        if interactive_terminal():
            menu()
        else:
            typer.echo(ctx.get_help())
            _legacy_hint(find_project_root(Path.cwd()))


def _print_result(result: SyncResult | BootstrapResult) -> None:
    for write in result.writes:
        state = tr("изменить", "change") if write.changed else tr("без изменений", "unchanged")
        typer.echo(f"{state}: {write.path}")
    if isinstance(result, SyncResult):
        for delete in result.deletes:
            state = (
                tr("удалить", "delete") if delete.changed else tr("отсутствует", "unchanged-delete")
            )
            typer.echo(f"{state}: {delete.path}")
        for warning in result.warnings:
            typer.echo(f"WARN: {warning}", err=True)


def _print_applied(result: SyncResult | BootstrapResult) -> None:
    if not terminal.keyboard_enabled():
        _print_result(result)
        return
    written = sum(item.changed for item in result.writes)
    removed = sum(item.changed for item in result.deletes) if isinstance(result, SyncResult) else 0
    typer.secho(
        tr(
            f"Записано файлов — {written}  ·  Удалено — {removed}",
            f"Files written — {written}  ·  Deleted — {removed}",
        ),
        bold=True,
    )
    if isinstance(result, SyncResult):
        for warning in result.warnings:
            typer.echo(f"WARN: {warning}", err=True)


def _print_preview(result: SyncResult, root: Path) -> bool:
    for write in result.writes:
        if write.changed:
            action = tr("ИЗМЕНИТЬ", "MODIFY") if write.path.exists() else tr("СОЗДАТЬ", "CREATE")
            typer.echo(f"  {action:<6} {write.path.relative_to(root)}")
    for delete in result.deletes:
        if delete.changed:
            typer.echo(f"  {tr('УДАЛИТЬ', 'DELETE'):<6} {delete.path.relative_to(root)}")
    for warning in result.warnings:
        typer.echo(f"  WARN  {warning}", err=True)
    return result.changed


def _confirm(message: str, *, yes: bool = False) -> bool:
    if yes or terminal.confirm_change(message):
        return True
    typer.echo(tr("Отменено. Изменений нет.", "Cancelled. No changes were made."))
    return False


def _print_project_onboarding(paths: ProjectPaths) -> None:
    typer.echo(
        "\n"
        + tr(
            "Заполните инструкции проекта.", "Project-specific instructions still need your input."
        )
    )
    typer.echo(
        tr(
            "Откройте агента в проекте и передайте ему запрос. Согласуйте факты перед записью.",
            "Open your preferred AI coding agent in this repository and give it the prompt below. "
            "Ask the agent to inspect the project, ask questions and write only confirmed facts.",
        )
    )
    typer.echo("\n" + tr("Запрос для агента", "Suggested prompt:") + "\n")
    typer.echo(project_onboarding_prompt(paths), nl=False)


def _wizard_manifest(root: Path, profile: str | None, ide: list[str] | None) -> ProjectManifest:
    if profile is not None and profile not in load_profiles(validate_modules=False):
        raise ConfigurationError(f"Unknown profile: {profile}")
    defaults = normalize_ides(ide, default_all=False)
    detections = detect_project(root)
    typer.echo(render_detection_report(root, detections=detections), nl=False)
    if profile is not None:
        typer.echo(f"Base profile: {profile}. The wizard adds rules to this profile.")
    manifest, selection = run_wizard(detections, rules_version=__version__, default_ides=defaults)
    if profile is not None:
        manifest.profile = profile
    typer.echo("\n" + render_selection_summary(selection), nl=False)
    typer.echo(tr("  Базовый профиль", "  Base profile:") + f" {manifest.profile}")
    return manifest


def _review_changes(
    root: Path,
    action: Callable[[bool], SyncResult],
    *,
    dry_run: bool = False,
    yes: bool = False,
) -> bool:
    preview = action(True)
    if not _print_preview(preview, root):
        typer.echo(tr("Всё актуально.", "Already up to date."))
        return False
    if dry_run:
        typer.echo(tr("Предпросмотр. Изменений нет.", "Dry run only. No changes were made."))
        return False
    if not _confirm(tr("Применить изменения?", "Apply these changes?"), yes=yes):
        return False
    if action(True) != preview:
        raise SafetyError("Files changed since preview. Review the new plan before applying.")
    _print_applied(action(False))
    return True


@app.command()
@handle_errors
def migrate(dry_run: DryRun = False, yes: Yes = False) -> None:
    """Review and move a legacy .ai-rules.toml project to AndyCraft."""
    root = find_project_root(Path.cwd())
    plan = prepare_migration(root)
    typer.echo(f"{root}\n  {LEGACY.manifest} -> {CURRENT.manifest}")
    if (root / LEGACY.project_file).is_file():
        typer.echo(f"  {LEGACY.project_file} -> {CURRENT.project_file}")
    typer.echo(
        tr(
            "Профили, агенты и режим контекста сохранятся.",
            "Profiles, agents and the context mode will be preserved.",
        )
    )
    if _review_changes(
        root, lambda preview: plan.result if preview else plan.apply(), dry_run=dry_run, yes=yes
    ):
        typer.echo(tr("Переход на AndyCraft завершён.", "Migration complete."))


@app.command()
def version() -> None:
    """Show the installed version."""
    typer.echo(f"AndyCraft {__version__}")


@app.command("init")
@handle_errors
def init_command(
    profile: str | None = None,
    ide: IdeOption = None,
    interactive: InteractiveOption = None,
    yes: Yes = False,
    dry_run: DryRun = False,
    context: Annotated[
        ContextMode | None, typer.Option(help="Deliver specialist guidance on demand or in full.")
    ] = None,
    model: Annotated[list[str] | None, typer.Option(help="Model ID. Repeat to combine.")] = None,
    scope: Annotated[list[str] | None, typer.Option(help="Applicable rule scope.")] = None,
    extra_profile: Annotated[list[str] | None, typer.Option(help="Additional profile.")] = None,
    mode: SelectionMode = SelectionMode.BALANCED,
    max_context_tokens: Annotated[int | None, typer.Option(min=1)] = None,
    progress_seconds: Annotated[int, typer.Option(min=1)] = 60,
    json_output: JsonOutput = False,
) -> None:
    """Set up project context in the current folder."""
    root = Path.cwd().resolve()
    paths = ProjectPaths(root)
    if paths.manifest.exists():
        if paths.layout == LEGACY:
            raise ConfigurationError(
                tr(
                    "Найден .ai-rules.toml. Для перехода выполните andycraft migrate.",
                    "Found .ai-rules.toml. Run andycraft migrate to upgrade.",
                )
            )
        if (
            interactive
            or not paths.lock.is_file()
            or (context is not None and load_manifest(paths.manifest).context_mode != context)
        ):
            raise ConfigurationError(
                "Existing manifest. Preview `andycraft sync --dry-run` "
                "or use `andycraft reconfigure`."
            )
        interactive = False
    context = context or ContextMode.COMPACT
    had_project_rules = paths.project_rules.exists()
    if interactive is None:
        interactive = (
            profile is None and not ide and not json_output and not yes and interactive_terminal()
        )
    if interactive:
        if json_output:
            raise ConfigurationError("Choose --json or --interactive.")
        manifest = _wizard_manifest(root, profile, ide)
        manifest.context_mode = context
        manifest.models = model or []
        manifest.scopes = scope or []
        manifest.extra_profiles = list(
            dict.fromkeys((*manifest.extra_profiles, *(extra_profile or [])))
        )
        manifest.selection_mode = mode
        manifest.max_context_tokens = max_context_tokens
        manifest.progress_seconds = progress_seconds
        typer.echo(tr("  Режим", "  Context:") + f" {context}")
        _review_changes(
            root,
            lambda preview: configure_project(
                root, manifest, dry_run=preview, replace_existing=False
            ),
            dry_run=dry_run,
            yes=yes,
        )
    else:
        result = init_project(
            root,
            profile=profile,
            dry_run=dry_run,
            ides=tuple(ide) if ide else None,
            context_mode=context,
            models=tuple(model or ()),
            scopes=tuple(scope or ()),
            extra_profiles=tuple(extra_profile or ()),
            selection_mode=mode,
            max_context_tokens=max_context_tokens,
            progress_seconds=progress_seconds,
        )
        if json_output:
            typer.echo(json.dumps(updates.result_data(result, root)))
            return
        _print_result(result)
    if not dry_run and not had_project_rules and paths.project_rules.exists():
        _print_project_onboarding(paths)


@app.command()
@handle_errors
def reconfigure(
    profile: str | None = None,
    ide: IdeOption = None,
    interactive: InteractiveOption = None,
    yes: Yes = False,
    dry_run: DryRun = False,
    context: Annotated[
        ContextMode | None, typer.Option(help="Override the saved context mode.")
    ] = None,
) -> None:
    """Replace the current configuration and preserve project instructions."""
    root = find_project_root(Path.cwd())
    paths = ProjectPaths(root)
    if not paths.manifest.exists():
        raise ConfigurationError("Project is not initialized. Run `andycraft init`.")
    previous = load_manifest(paths.manifest)
    had_project_rules = paths.project_rules.exists()
    preview = uninstall_project(root, purge=False, dry_run=True)
    typer.echo(
        tr(
            "Текущая конфигурация AndyCraft будет заменена.",
            "Current AndyCraft configuration will be replaced.",
        )
    )
    typer.echo(
        tr(
            "План удаления и перезаписи файлов",
            "The following managed data will be removed or rewritten:",
        )
    )
    _print_preview(preview, root)
    if had_project_rules:
        typer.echo(
            tr(
                f"  ОСТАВИТЬ {paths.layout.project_file}",
                f"  KEEP   {paths.layout.project_file} (user-owned project instructions)",
            )
        )
    if not dry_run and not _confirm(
        tr("Перейти к настройке?", "Continue to configuration?"), yes=yes
    ):
        return
    if interactive is None:
        interactive = profile is None and not ide
    if interactive:
        manifest = _wizard_manifest(root, profile, ide)
    else:
        manifest = detected_manifest(root, profile=profile, ides=tuple(ide) if ide else None)
    manifest.context_mode = context or previous.context_mode
    manifest.max_context_bytes = previous.max_context_bytes
    manifest.always_modules = previous.always_modules
    manifest.models = previous.models
    manifest.scopes = previous.scopes
    manifest.pins = previous.pins
    manifest.progress_seconds = previous.progress_seconds
    manifest.selection_mode = previous.selection_mode
    manifest.max_context_tokens = previous.max_context_tokens
    typer.echo(tr("  Режим", "  Context:") + f" {manifest.context_mode}")
    _review_changes(
        root,
        lambda preview: configure_project(root, manifest, dry_run=preview, replace_existing=True),
        dry_run=dry_run,
        yes=yes,
    )
    if not dry_run and not had_project_rules and paths.project_rules.exists():
        _print_project_onboarding(paths)


@app.command()
@handle_errors
def uninstall(
    purge: Annotated[bool, typer.Option(help="Also delete user-owned project.md.")] = False,
    yes: Yes = False,
    dry_run: DryRun = False,
) -> None:
    """Remove managed files and blocks after reviewing the plan."""
    root = find_project_root(Path.cwd())
    paths = ProjectPaths(root)
    preview = uninstall_project(root, purge=purge, dry_run=True)
    typer.echo(
        tr("AndyCraft будет удалён из проекта.", "AndyCraft will be removed from this project.")
    )
    typer.echo(
        tr(
            "План удаления и изменения файлов",
            "The following managed data will be deleted or modified:",
        )
    )
    changed = _print_preview(preview, root)
    if not purge and paths.project_rules.exists():
        typer.echo(
            tr(
                f"  ОСТАВИТЬ {paths.layout.project_file}",
                f"  KEEP   {paths.layout.project_file} (use --purge to delete it)",
            )
        )
    if not changed:
        typer.echo("No AndyCraft-managed project data was found.")
        return
    if dry_run:
        typer.echo(tr("Предпросмотр. Изменений нет.", "Dry run only. No changes were made."))
        return
    if _confirm(tr("Удалить AndyCraft из проекта?", "Continue with uninstall?"), yes=yes):
        _print_applied(uninstall_project(root, purge=purge, dry_run=False))


@app.command()
@handle_errors
def sync(
    ide: IdeOption = None,
    dry_run: DryRun = False,
    check: Annotated[bool, typer.Option("--check", help="Fail on drift without writing.")] = False,
    json_output: JsonOutput = False,
) -> None:
    """Refresh generated rules. An agent override applies only to this run."""
    root = find_project_root(Path.cwd())
    if not check and not json_output:
        _legacy_hint(root)
    result = sync_project(root, dry_run=dry_run or check, ides=tuple(ide) if ide else None)
    if json_output:
        typer.echo(json.dumps(updates.result_data(result, root)))
        if check and (result.changed or result.warnings):
            raise typer.Exit(1)
        return
    if check:
        if _print_preview(result, root):
            raise typer.Exit(code=1)
        typer.echo(tr("Всё актуально.", "Already up to date."))
    else:
        _print_result(result)


@app.command("add")
@handle_errors
def add_command(selection: str, dry_run: DryRun = False) -> None:
    """Add a profile or rule by its catalog ID."""
    root = find_project_root(Path.cwd())
    _print_result(add_selection(root, selection=selection, dry_run=dry_run))


@app.command()
@handle_errors
def detect(json_output: JsonOutput = False) -> None:
    """Inspect the stack and suggest profiles."""
    root = find_project_root(Path.cwd())
    if json_output:
        paths = ProjectPaths(root)
        manifest = load_manifest(paths.manifest) if paths.manifest.is_file() else None
        profile = build_project_profile(
            root,
            harnesses=normalize_ides(manifest.ides, default_all=True) if manifest else (),
            models=manifest.models if manifest else (),
        )
        typer.echo(json.dumps(asdict(profile)))
        return
    typer.echo(render_detection_report(root), nl=False)


@app.command()
@handle_errors
def facts(
    source: Annotated[str | None, typer.Option(help="Create a project.md source marker.")] = None,
    json_output: JsonOutput = False,
) -> None:
    """Inspect local evidence without running project commands or adopting rules."""
    root = find_project_root(Path.cwd())
    if source is not None:
        if json_output:
            raise ConfigurationError("Use --source or --json separately.")
        typer.echo(source_marker(root, source))
        return
    observations = discover_facts(root)
    if json_output:
        typer.echo(json.dumps([asdict(item) for item in observations]))
        return
    typer.echo(
        tr(
            "Наблюдения по файлам проекта. Уточните их применимость перед записью.",
            "Local observations. Review applicability before adding project requirements.",
        )
    )
    for item in observations:
        typer.echo(f"  {item.key}  {item.confidence}  {', '.join(item.evidence)}")


@app.command("context")
@handle_errors
def context_command(
    module: Annotated[str, typer.Argument(help="Exact selected module ID.")] = "",
) -> None:
    """List selected topics or read a single module without changing project files."""
    typer.echo(selected_context(find_project_root(Path.cwd()), module), nl=False)


@app.command()
@handle_errors
def explain(
    json_output: JsonOutput = False,
    compare_instructions: Annotated[
        Path | None, typer.Option(help="Compare persistent bullets with one local UTF-8 file.")
    ] = None,
) -> None:
    """Show rule sources, delivery mode and per-agent context estimates."""
    root = find_project_root(Path.cwd())
    typer.echo(
        explain_project(root, json_output=json_output, compare_instructions=compare_instructions),
        nl=False,
    )


@app.command()
def doctor(
    strict: Annotated[bool, typer.Option("--strict", help="Fail on warnings as well.")] = False,
    json_output: JsonOutput = False,
    codex_skills: Annotated[
        Path | None, typer.Option(help="Check a Codex skills/list JSON file for duplicate names.")
    ] = None,
) -> None:
    """Check configuration, instructions and generated files without writing."""
    try:
        root = find_project_root(Path.cwd())
        if not json_output:
            _legacy_hint(root)
        findings = doctor_project(root, codex_skills=codex_skills)
    except (AndyCraftError, OSError, UnicodeError) as exc:
        findings = (DoctorFinding("ERROR", "project_read_error", str(exc)),)
    if json_output:
        typer.echo(json.dumps([asdict(item) for item in findings]))
    else:
        for finding in findings:
            typer.echo(f"{finding.level} {finding.code}: {finding.message}")
    if any(item.level == "ERROR" or (strict and item.level == "WARN") for item in findings):
        raise typer.Exit(code=1)


@app.command()
@handle_errors
def bootstrap(ide: IdeOption = None, dry_run: DryRun = False) -> None:
    """Install the universal core in supported user-level agent files."""
    _print_result(_bootstrap_plan(ide, dry_run=dry_run))


def _bootstrap_plan(ide: list[str] | None, *, dry_run: bool) -> BootstrapResult:
    codex_raw = os.environ.get("CODEX_HOME")
    copilot_raw = os.environ.get("COPILOT_HOME")
    return bootstrap_global(
        Path.home(),
        codex_home=Path(codex_raw).expanduser() if codex_raw else None,
        copilot_home=Path(copilot_raw).expanduser() if copilot_raw else None,
        dry_run=dry_run,
        ides=tuple(ide) if ide else None,
    )


@app.command()
@handle_errors
def catalog(
    query: Annotated[str, typer.Argument(help="Filter by ID or description.")] = "",
    json_output: JsonOutput = False,
) -> None:
    """Search available agents, profiles and rules."""
    entries = catalog_entries(query)
    if json_output:
        typer.echo(json.dumps([asdict(entry) for entry in entries]))
        return
    if not entries:
        typer.echo(tr("Совпадений нет.", "No matches."))
    for entry in entries:
        typer.echo(f"{entry.kind:<8} {entry.id:<32} {entry.description}")


def _browse(root: Path, *, initialized: bool) -> None:
    query = terminal.ask(
        tr("Название или ID (Enter покажет все)", "Search by name or ID (Enter for all)")
    )
    if not initialized:
        catalog(query)
        terminal.wait_for_back()
        return
    entries = catalog_entries(query)
    choices = {}
    for entry in entries:
        if entry.kind == "agent":
            typer.echo(f"  {entry.description}  (--ide {entry.id})")
        else:
            choices[entry.id] = f"{entry.id}  {entry.description}"
    if choices:
        selected = select(tr("Добавить профиль или правило", "Add a profile or rule"), choices)
        if selected != "q":
            _review_changes(root, partial(add_selection, root, selected))
    elif not entries:
        typer.echo(tr("Совпадений нет.", "No matches."))


def _settings(paths: ProjectPaths) -> None:
    while True:
        original = read_project_input(paths.root, paths.manifest, normalize_newlines=False)
        manifest = load_manifest(paths.manifest)
        try:
            choice = menus.edit_setting(manifest)
        except typer.Abort:
            return
        if choice == "q":
            return
        if choice != "back":
            _review_setting(paths, manifest, choice, original)


def _review_setting(
    paths: ProjectPaths, manifest: ProjectManifest, choice: str, original: str
) -> None:
    value = {
        "agents": ("ides", manifest.ides),
        "mode": ("context_mode", manifest.context_mode),
        "pins": ("always_modules", manifest.always_modules),
        "budget": ("max_context_bytes", manifest.max_context_bytes),
    }
    key, setting = value[choice]
    typer.echo(
        f"{key} = {json.dumps(setting, ensure_ascii=False)}"
        if setting is not None
        else tr("Лимит отключён", "Budget disabled")
    )

    def update(preview: bool) -> SyncResult:
        if read_project_input(paths.root, paths.manifest, normalize_newlines=False) != original:
            raise SafetyError(
                tr(
                    "Файл настроек изменился. Откройте настройки заново.",
                    "Manifest changed. Reopen project settings and review again.",
                )
            )
        return configure_project(
            paths.root,
            manifest,
            dry_run=preview,
            replace_existing=choice == "agents",
            preserve_manifest=True,
        )

    _review_changes(paths.root, update)


def _global_setup() -> None:
    agents = menus.choose_global_agents()
    plan = _bootstrap_plan(agents, dry_run=True)
    _print_result(plan)
    if any(write.changed for write in plan.writes) and _confirm(
        tr("Обновить файлы пользователя?", "Update these user-level files?")
    ):
        _print_applied(_bootstrap_plan(agents, dry_run=False))


def _menu_action(choice: str, paths: ProjectPaths) -> None:
    root = paths.root
    if choice == "init":
        init_command(interactive=True)
    elif choice == "doctor":
        doctor()
    elif choice == "sync":
        _review_changes(root, partial(sync_project, root, restore_managed=True))
    elif choice == "catalog":
        _browse(root, initialized=paths.manifest.is_file())
    elif choice == "settings":
        _settings(paths)
    elif choice == "context":
        topic = menus.choose_context(paths)
        if topic != "q":
            context_command(topic)
            terminal.wait_for_back()
    elif choice == "source":
        source = terminal.ask(tr("Путь к файлу в проекте", "Project-relative file path"))
        if source:
            facts(source=source)
            terminal.wait_for_back()
    elif choice == "prompt":
        _print_project_onboarding(paths)
    elif choice == "detect":
        typer.echo(render_detection_report(root), nl=False)
    elif choice == "facts":
        facts()
    elif choice == "explain":
        explain()
    elif choice == "language":
        menus.choose_language()
    elif choice == "bootstrap":
        _global_setup()
    elif choice == "reconfigure":
        reconfigure()
    elif choice == "uninstall":
        uninstall()
    elif choice == "migrate":
        migrate()


@app.command()
@handle_errors
def menu() -> None:
    """Open the interactive project menu."""
    offered = False
    while True:
        paths = ProjectPaths(find_project_root(Path.cwd()))
        initialized = paths.manifest.is_file()
        if not initialized:
            paths = ProjectPaths(Path.cwd().resolve())
        try:
            if initialized and paths.layout == LEGACY and not offered:
                offered = True
                choice = menus.offer_upgrade(paths.root)
            else:
                choice = menus.home_choice(paths, initialized=initialized)
        except (typer.Abort, EOFError, KeyboardInterrupt):
            return
        if choice == "q":
            return
        if choice == "skip":
            continue
        try:
            _menu_action(choice, paths)
            if choice in {"facts", "explain", "detect", "doctor", "prompt"}:
                terminal.wait_for_back()
        except typer.Exit as exc:
            # Commands have already displayed their diagnostics. Keep the menu usable.
            if exc.exit_code != 1:
                raise
            terminal.wait_for_back()
        except (AndyCraftError, OSError, UnicodeError) as exc:
            typer.echo(f"Error: {exc}", err=True)
        except typer.Abort:
            continue
        except (EOFError, KeyboardInterrupt):
            return
