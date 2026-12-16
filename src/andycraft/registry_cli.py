from __future__ import annotations

import json
from collections.abc import Callable
from functools import wraps
from pathlib import Path
from typing import Annotated

import typer

from andycraft.errors import AndyCraftError, ConfigurationError
from andycraft.ides import normalize_ides
from andycraft.models import ProjectManifest
from andycraft.precedence import compose_effective_rules, rule_issues, validate_catalog_integrity
from andycraft.profiles import load_profiles
from andycraft.project import find_project_root
from andycraft.registry_index import record, reindex, search
from andycraft.registry_sources import refresh_sources, verify_catalog
from andycraft.rules import load_rules, resolve_pins, validate_relations
from andycraft.terminal import tr

registry_app = typer.Typer(help="Verify the bundled registry and review official sources.")
rules_app = typer.Typer(help="Find rules, inspect their provenance and manage project selection.")
JsonOutput = Annotated[bool, typer.Option("--json", help="Print machine-readable JSON.")]


def handle_errors[**P](action: Callable[P, None]) -> Callable[P, None]:
    @wraps(action)
    def wrapped(*args: P.args, **kwargs: P.kwargs) -> None:
        try:
            action(*args, **kwargs)
        except (AndyCraftError, OSError, UnicodeError) as exc:
            if kwargs.get("json_output"):
                typer.echo(json.dumps({"error": str(exc)}))
            else:
                typer.echo(f"Error: {exc}", err=True)
            raise typer.Exit(code=1) from exc

    return wrapped


def _report(report: dict[str, object], json_output: bool) -> None:
    if json_output:
        typer.echo(json.dumps(report))
        return
    for label, value in report.items():
        if isinstance(value, list):
            typer.echo(f"{label} ({len(value)})")
            for item in value:
                typer.echo(f"  {item}")
        else:
            typer.echo(f"{label:<18} {value}")


@registry_app.command("validate")
@handle_errors
def validate(
    expected_sha256: Annotated[
        str | None, typer.Option(help="Independent catalog reference (64 hexadecimal digits).")
    ] = None,
    json_output: JsonOutput = False,
) -> None:
    """Verify integrity, rule versions, relationships and all bundled profiles offline."""
    digest = verify_catalog(expected_sha256)
    rules = load_rules()
    history = load_rules(history=True)
    for key, old in history.items():
        if old.id not in rules or old.version == rules[old.id].version:
            raise ConfigurationError(f"Unknown or duplicate historical rule: {key}")
        validate_relations({**rules, old.id: old})
    profiles = load_profiles()
    validate_catalog_integrity(profiles, rules)
    for name in profiles:
        compose_effective_rules(ProjectManifest(profile=name), profiles, rules)
    issues = [
        {"code": code, "message": message} for code, message in rule_issues(tuple(rules.values()))
    ]
    _report(
        {
            "valid": True,
            "sha256": digest,
            "external_sha256_verified": expected_sha256 is not None,
            "rules": len(rules),
            "history": len(history),
            "profiles": len(profiles),
            "issues": issues,
        },
        json_output,
    )


@registry_app.command("reindex")
@handle_errors
def reindex_command(
    rebuild: Annotated[bool, typer.Option(help="Replace the entire local index.")] = False,
    json_output: JsonOutput = False,
) -> None:
    """Regenerate changed search entries in .andycraft/registry/index.json."""
    _report(reindex(find_project_root(Path.cwd()), rebuild=rebuild), json_output)


@registry_app.command("refresh")
@handle_errors
def refresh(
    dry_run: Annotated[
        bool, typer.Option(help="Check online without saving observations.")
    ] = False,
    json_output: JsonOutput = False,
) -> None:
    """Check approved official URLs online. Never install suggestions or change rule status."""
    verify_catalog()
    _report(
        refresh_sources(find_project_root(Path.cwd()), load_rules(), dry_run=dry_run), json_output
    )


def _show(rows: list[dict[str, object]], json_output: bool) -> None:
    if json_output:
        typer.echo(json.dumps(rows))
        return
    if not rows:
        typer.echo(tr("Совпадений нет.", "No matches."))
    for row in rows:
        typer.echo(f"{row['id']:<36} {row['version']:<10} {row['status']:<16} {row['title']}")


@rules_app.command("list")
@handle_errors
def list_rules(json_output: JsonOutput = False) -> None:
    """List current catalog entries, including inactive rules."""
    _show(search(find_project_root(Path.cwd())), json_output)


@rules_app.command("search")
@handle_errors
def search_rules(
    query: Annotated[str, typer.Argument(help="Match every word in rule text or metadata.")] = "",
    category: str | None = None,
    tag: str | None = None,
    model: str | None = None,
    harness: str | None = None,
    source: str | None = None,
    source_type: str | None = None,
    verified: Annotated[str | None, typer.Option(help="Verification date YYYY-MM-DD.")] = None,
    status: str | None = None,
    evidence: str | None = None,
    scope: str | None = None,
    json_output: JsonOutput = False,
) -> None:
    """Combine free text and filters. Model and harness include compatible wildcard rules."""
    if harness is not None:
        normalize_ides([harness], default_all=False)
    rows = search(
        find_project_root(Path.cwd()),
        query,
        category=category,
        tag=tag,
        model=model,
        harness=harness,
        source=source,
        source_type=source_type,
        verified=verified,
        status=status,
        evidence=evidence,
        scope=scope,
    )
    _show(rows, json_output)


@rules_app.command("info")
@handle_errors
def info(rule_id: str, version: str | None = None, json_output: JsonOutput = False) -> None:
    """Show one rule, optionally at a specific bundled version."""
    rules = load_rules()
    if rule_id not in rules:
        raise ConfigurationError(f"Unknown rule: {rule_id}")
    if version is not None:
        rules = resolve_pins(rules, {rule_id: version})
    row = record(rules[rule_id])
    if json_output:
        typer.echo(json.dumps(row))
        return
    instruction = row.pop("instruction")
    for label, value in row.items():
        display = ", ".join(value) if isinstance(value, list) else str(value)
        if display:
            typer.echo(f"{label:<22} {display}")
    typer.echo(f"\n{instruction}", nl=False)
