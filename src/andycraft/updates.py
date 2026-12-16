"""Project-level commands share the same render plan as sync and the setup wizard."""

from __future__ import annotations

import json
from difflib import unified_diff
from pathlib import Path
from typing import Annotated

import typer

from andycraft.errors import ConfigurationError
from andycraft.explain import project_selection
from andycraft.filesystem import plan_items
from andycraft.installation import read_local, read_lock, rollback_project
from andycraft.lifecycle import configure_project
from andycraft.manifest import LIST_FIELDS, load_manifest, parse_manifest
from andycraft.models import PlannedWrite, SyncResult
from andycraft.project import ProjectPaths, find_project_root
from andycraft.registry_cli import JsonOutput, handle_errors, rules_app
from andycraft.rules import load_rules
from andycraft.sync import sync_project
from andycraft.transactions import recover_project

DryRun = Annotated[bool, typer.Option("--dry-run", help="Preview without writing files.")]


def _paths() -> ProjectPaths:
    paths = ProjectPaths(find_project_root(Path.cwd()))
    if not paths.manifest.is_file():
        raise ConfigurationError("Initialize with andycraft init first.")
    return paths


def result_data(result: SyncResult, root: Path) -> dict[str, object]:
    return {
        "changed": result.changed,
        "writes": [w.path.relative_to(root).as_posix() for w in result.writes if w.changed],
        "deletes": [d.path.relative_to(root).as_posix() for d in result.deletes if d.changed],
        "warnings": result.warnings,
        "profiles": result.selected_profiles,
    }


def _preview(paths: ProjectPaths, result: SyncResult) -> dict[str, object]:
    data = result_data(result, paths.root)
    patches = []
    for item in plan_items(result.writes, result.deletes):
        # Never echo unrelated manifest settings, rollback contents or surrounding user text.
        if not item.changed or item.path in (paths.undo, paths.project_rules):
            continue
        name = item.path.relative_to(paths.root).as_posix()
        before = read_local(paths, item.path) or ""
        after = item.content if isinstance(item, PlannedWrite) else ""
        if item.path == paths.manifest:
            old_settings, new_settings = parse_manifest(before), parse_manifest(after)
            for field in (
                "profile",
                "ides",
                "selection_mode",
                "context_mode",
                "progress_seconds",
                "max_context_bytes",
                "max_context_tokens",
                *LIST_FIELDS,
                "pins",
            ):
                old_value, new_value = getattr(old_settings, field), getattr(new_settings, field)
                if old_value != new_value:
                    patches.append(f"{field}: {old_value} -> {new_value}")
            continue
        if item.path == paths.lock:
            old = read_lock(paths) or {"rules": {}}
            new = json.loads(after)["rules"]
            for key in sorted(old["rules"].keys() | new.keys()):
                previous = old["rules"].get(key, {})
                current = new.get(key, {})
                if previous != current:
                    patches.append(
                        f"{key}: {previous.get('version', '-')} -> "
                        f"{current.get('version', '-')} ({current.get('delivery', 'removed')})"
                    )
            continue
        lines = unified_diff(
            before.splitlines(), after.splitlines(), f"a/{name}", f"b/{name}", n=0, lineterm=""
        )
        patches.extend(lines)
    data["diff"] = "\n".join(patches)
    return data


def _show(paths: ProjectPaths, result: SyncResult, preview: bool, json_output: bool) -> None:
    data = _preview(paths, result) if preview else result_data(result, paths.root)
    if json_output:
        typer.echo(json.dumps(data))
    else:
        for warning in result.warnings:
            typer.echo(f"WARN {warning}", err=True)
        for item in plan_items(result.writes, result.deletes):
            if item.changed:
                action = "write" if isinstance(item, PlannedWrite) else "delete"
                typer.echo(f"{action} {item.path.relative_to(paths.root)}")
        if data.get("diff"):
            typer.echo(data["diff"])
        if not result.changed:
            typer.echo("Already up to date.")


@handle_errors
def update(
    check: Annotated[bool, typer.Option("--check", help="Exit 1 for pending changes.")] = False,
    dry_run: DryRun = False,
    json_output: JsonOutput = False,
    restore_managed: Annotated[
        bool, typer.Option(help="Replace reviewed local managed edits.")
    ] = False,
) -> None:
    """Compare or apply the bundled registry. Never fetch remote instructions."""
    paths = _paths()
    preview = check or dry_run
    result = sync_project(paths.root, dry_run=preview, restore_managed=restore_managed)
    _show(paths, result, dry_run, json_output)
    if check and (result.changed or result.warnings):
        raise typer.Exit(1)


@handle_errors
def diff(json_output: JsonOutput = False) -> None:
    """Preview project changes without applying them."""
    update(dry_run=True, json_output=json_output)


@handle_errors
def rollback(dry_run: DryRun = False, json_output: JsonOutput = False) -> None:
    """Restore the previous managed installation, preserving surrounding user text."""
    paths = _paths()
    result = rollback_project(paths.root, dry_run=dry_run)
    _show(paths, result, dry_run, json_output)


@handle_errors
def recover(dry_run: DryRun = False, json_output: JsonOutput = False) -> None:
    """Undo an interrupted project write. Preview paths with --dry-run."""
    root = find_project_root(Path.cwd())
    result = recover_project(root, dry_run=dry_run)
    data = result_data(result, root)
    if json_output:
        typer.echo(json.dumps(data))
    elif not result.changed:
        typer.echo("No interrupted project write.")
    else:
        for item in plan_items(result.writes, result.deletes):
            action = "restore" if isinstance(item, PlannedWrite) else "delete"
            typer.echo(f"{action} {item.path.relative_to(root)}")


@rules_app.command("explain")
@handle_errors
def explain_rule(
    rule_id: Annotated[str | None, typer.Argument()] = None,
    json_output: JsonOutput = False,
) -> None:
    """Explain inclusion, exclusion and origin for one rule or the whole catalog."""
    manifest, selected = project_selection(_paths())
    catalog = load_rules()
    if rule_id and rule_id not in catalog:
        raise ConfigurationError(f"Unknown rule: {rule_id}")
    installed = {r.id: r for r in (*selected.rules, *selected.on_demand)}
    rows = []
    for key in [rule_id] if rule_id else sorted(catalog):
        rule = installed.get(key, catalog[key])
        delivery = "persistent" if key in selected.modules else "on_demand"
        rows.append(
            {
                "id": key,
                "version": rule.version,
                "version_pin": manifest.pins.get(key),
                "delivery": delivery if key in installed else "excluded",
                "reason": selected.sources.get(key, selected.excluded.get(key)),
                "rationale": rule.rationale,
                "sources": rule.sources,
                "status": rule.status,
                "estimated_tokens": rule.estimated_tokens,
                "native_behavior": rule.native_behavior,
            }
        )
    if json_output:
        typer.echo(json.dumps(rows[0] if rule_id else rows))
        return
    for row in rows:
        typer.echo(f"{row['id']}@{row['version']}  {row['delivery']}  {row['reason']}")
        if rule_id:
            typer.echo(row["rationale"])
            for source in installed.get(rule_id, catalog[rule_id]).sources:
                typer.echo(source)


def _change(
    action: str, rule_id: str, dry_run: bool, json_output: bool, version: str | None = None
) -> None:
    paths = _paths()
    rules = load_rules()
    if rule_id not in rules:
        raise ConfigurationError(f"Unknown rule: {rule_id}")
    manifest = load_manifest(paths.manifest)
    if action == "enable":
        if rule_id in manifest.exclude_modules:
            manifest.exclude_modules.remove(rule_id)
        if rule_id not in manifest.always_modules:
            manifest.always_modules.append(rule_id)
    elif action == "disable":
        for modules in (manifest.always_modules, manifest.include_modules):
            if rule_id in modules:
                modules.remove(rule_id)
        if rule_id not in manifest.exclude_modules:
            manifest.exclude_modules.append(rule_id)
    elif action == "pin":
        receipt = read_lock(paths)
        current = receipt["rules"].get(rule_id, {}) if receipt else {}
        if rule_id not in project_selection(paths)[1].sources:
            raise ConfigurationError("Enable this rule before pinning it.")
        manifest.pins[rule_id] = version or current.get("version") or rules[rule_id].version
    else:
        manifest.pins.pop(rule_id, None)
    result = configure_project(
        paths.root, manifest, dry_run=dry_run, replace_existing=False, preserve_manifest=True
    )
    _show(paths, result, dry_run, json_output)


@rules_app.command()
@handle_errors
def enable(rule_id: str, dry_run: DryRun = False, json_output: JsonOutput = False) -> None:
    """Include a reviewed rule in persistent project instructions."""
    _change("enable", rule_id, dry_run, json_output)


@rules_app.command()
@handle_errors
def disable(rule_id: str, dry_run: DryRun = False, json_output: JsonOutput = False) -> None:
    """Exclude an optional rule from project instructions."""
    _change("disable", rule_id, dry_run, json_output)


@rules_app.command()
@handle_errors
def pin(
    rule_id: str,
    version: Annotated[str | None, typer.Argument()] = None,
    dry_run: DryRun = False,
    json_output: JsonOutput = False,
) -> None:
    """Pin an installed rule to its current version or a bundled historical version."""
    _change("pin", rule_id, dry_run, json_output, version)


@rules_app.command()
@handle_errors
def unpin(rule_id: str, dry_run: DryRun = False, json_output: JsonOutput = False) -> None:
    """Follow the current bundled version again."""
    _change("unpin", rule_id, dry_run, json_output)
