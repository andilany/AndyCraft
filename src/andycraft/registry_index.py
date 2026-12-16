"""Reproducible, disposable search index. Installation never consumes these rows."""

from __future__ import annotations

import json
from collections.abc import Iterator
from dataclasses import fields
from pathlib import Path
from typing import cast

from andycraft.errors import ConfigurationError
from andycraft.filesystem import WriteScope, apply_writes, read_project_input
from andycraft.models import PlannedWrite, RuleDocument
from andycraft.rules import load_rules, matches

type Row = dict[str, object]
_PATH = ".andycraft/registry/index.json"
_SCHEMA = "andycraft.index.v1"
_ALIASES = {"scopes": "scope", "body": "instruction"}
_FIELDS = {field.name: _ALIASES.get(field.name, field.name) for field in fields(RuleDocument)}
_EXACT = {
    "category": "category",
    "status": "status",
    "source_type": "source_type",
    "evidence": "evidence_level",
    "verified": "last_verified_at",
}
_FILTERS = {*_EXACT, "tag", "model", "harness", "source", "scope"}


def _values(rule: RuleDocument) -> Iterator[tuple[str, object]]:
    for field, column in _FIELDS.items():
        value = getattr(rule, field)
        yield column, list(value) if isinstance(value, tuple) else str(value)
    yield "estimated_tokens", rule.estimated_tokens


def record(rule: RuleDocument) -> Row:
    return dict(_values(rule))


def _search_fields(rule: RuleDocument) -> list[str]:
    # NUL cannot occur in a validated field. Split cached text to check it against
    # the package without regenerating the search column or trusting a local digest.
    return [rule.id, rule.title, rule.description, rule.rationale, *rule.tags, rule.body]


def _load(
    root: Path, *, writing: bool = False, rebuild: bool = False
) -> tuple[str | None, dict[str, Row]]:
    try:
        raw = read_project_input(root, root / _PATH, max_bytes=8 * 1024 * 1024)
    except FileNotFoundError:
        return None, {}
    except UnicodeError as exc:
        if not writing:
            return None, {}
        raise ConfigurationError(
            f"Invalid UTF-8 in {_PATH}. Save the file elsewhere before registry reindex --rebuild."
        ) from exc
    try:
        data = json.loads(raw)
        if (
            isinstance(data, dict)
            and data.get("schema") == _SCHEMA
            and isinstance(data.get("rules"), dict)
        ):
            return raw, data["rules"]
    except (ValueError, RecursionError):
        # A damaged cache cannot affect a read-only query. Replacing it requires --rebuild.
        if writing and not rebuild:
            raise ConfigurationError(f"Corrupt {_PATH}. Use registry reindex --rebuild.") from None
    if writing and not rebuild:
        raise ConfigurationError(f"Unknown {_PATH}. Inspect it before using --rebuild.")
    return raw, {}


def _rows(cached: dict[str, Row]) -> tuple[dict[str, Row], int]:
    # Verify every reused field against the package. A project can forge its own hashes.
    result: dict[str, Row] = {}
    reused = 0
    for key, rule in sorted(load_rules().items()):
        row = cached.get(key)
        parts = _search_fields(rule)
        if (
            isinstance(row, dict)
            and len(row) == len(_FIELDS) + 2
            and type(row.get("estimated_tokens")) is int
            and all(row.get(field) == value for field, value in _values(rule))
            and isinstance(row.get("search_text"), str)
            and str(row["search_text"]).split("\0", len(parts)) == parts
        ):
            result[key] = row
            reused += 1
        else:
            result[key] = {**record(rule), "search_text": "\0".join(parts)}
    return result, reused


def reindex(root: Path, *, rebuild: bool = False) -> dict[str, object]:
    raw, cached = _load(root, writing=True, rebuild=rebuild)
    rows, reused = _rows({} if rebuild else cached)
    content = (
        json.dumps({"schema": _SCHEMA, "rules": rows}, ensure_ascii=False, sort_keys=True, indent=2)
        + "\n"
    )
    target = root / _PATH
    apply_writes(
        [PlannedWrite(target, content, content != raw)],
        dry_run=False,
        scope=WriteScope(root, allowed_exact=frozenset({target})),
    )
    return {
        "total": len(rows),
        "changed": len(rows) - reused,
        "reused": reused,
        "removed": len(cached.keys() - rows.keys()),
        "rebuilt": rebuild,
        "path": _PATH,
    }


def _matches(row: Row, filters: dict[str, str], terms: list[str]) -> bool:
    for key, value in filters.items():
        if key in _EXACT and str(row[_EXACT[key]]).casefold() != value:
            return False
        if key in {"tag", "scope"}:
            values = cast(list[str], row["tags" if key == "tag" else "scope"])
            if not any(item.casefold() == value for item in values):
                return False
        if key in {"model", "harness"}:
            column = "supported_models" if key == "model" else "supported_harnesses"
            if not matches(value, [p.casefold() for p in cast(list[str], row[column])]):
                return False
        if key == "source" and not any(
            value in link.casefold() for link in cast(list[str], row["sources"])
        ):
            return False
    if not terms:
        return True
    text = str(row["search_text"]).casefold()
    return all(term in text for term in terms)


def search(root: Path, query: str = "", **filters: str | None) -> list[Row]:
    unknown = filters.keys() - _FILTERS
    if unknown:
        raise ConfigurationError("Unknown search filter: " + ", ".join(sorted(unknown)))
    selected = {k: v.strip().casefold() for k, v in filters.items() if v and v.strip()}
    terms = query.casefold().split()
    _, cached = _load(root)
    rows, _ = _rows(cached)
    return [
        {key: value for key, value in row.items() if key != "search_text"}
        for row in rows.values()
        if _matches(row, selected, terms)
    ]
