from __future__ import annotations

from pathlib import Path

import tomlkit
from tomlkit import TOMLDocument
from tomlkit.exceptions import TOMLKitError

from andycraft.errors import ConfigurationError
from andycraft.filesystem import input_digest, read_project_input
from andycraft.ides import SUPPORTED_IDES, normalize_ides
from andycraft.models import ContextMode, ProjectManifest, SelectionMode
from andycraft.precedence import MANIFEST_MODULES
from andycraft.rules import RULE_ID, VERSION

SECTIONS = (
    "language",
    "backend",
    "data",
    "messaging",
    "security",
    "frontend",
    "ml",
    "infrastructure",
)
LIST_FIELDS = (
    "extra_profiles",
    "include_modules",
    "exclude_modules",
    "always_modules",
    "models",
    "scopes",
)


def _names(field: str, value: object) -> list[str]:
    if not isinstance(value, list) or not all(
        isinstance(item, str) and item.strip() and item.isprintable() for item in value
    ):
        raise ConfigurationError(f"Manifest `{field}` must be an array of non-empty strings")
    return value


def _as_bool_dict(section: str, value: object) -> dict[str, bool]:
    if not isinstance(value, dict):
        raise ConfigurationError(f"Manifest `{section}` must be a table")
    result: dict[str, bool] = {}
    for key, item in value.items():
        if isinstance(item, bool):
            result[key] = item
        elif (section, key) in MANIFEST_MODULES:
            raise ConfigurationError(f"Manifest `{section}.{key}` must be a boolean")
        # Leave extension values of other types intact in the original TOML document.
    return result


def _as_frontend_dict(value: object) -> dict[str, bool | str]:
    if not isinstance(value, dict):
        raise ConfigurationError("Manifest `frontend` must be a table")
    result: dict[str, bool | str] = {}
    for key, item in value.items():
        key_known = ("frontend", key) in MANIFEST_MODULES
        if key_known and isinstance(item, str) and item.strip().lower() in {"", "true", "false"}:
            raise ConfigurationError(f"Use an unquoted boolean for `frontend.{key}`")
        if isinstance(item, (bool, str)):
            result[key] = item
        elif key_known:
            raise ConfigurationError(f"Manifest `frontend.{key}` must be a boolean or string")
    return result


def load_manifest(path: Path) -> ProjectManifest:
    try:
        raw = read_project_input(path.parent, path, normalize_newlines=False)
        manifest = parse_manifest(raw.replace("\r\n", "\n").replace("\r", "\n"))
        manifest.source_digest = input_digest(raw)
        return manifest
    except (OSError, UnicodeError, RecursionError):
        raise ConfigurationError(f"Cannot read manifest {path} as UTF-8 TOML") from None


def parse_manifest(text: str) -> ProjectManifest:
    data = _document(text).unwrap()

    version = data.get("version", 1)
    if type(version) is not int or version != 1:
        raise ConfigurationError("Manifest `version` must be the integer 1")
    profile = data.get("profile", "python-backend")
    if not isinstance(profile, str) or not profile.strip() or not profile.isprintable():
        raise ConfigurationError("Manifest `profile` must be a non-empty string")
    rules_version = data.get("rules_version", "")
    if not isinstance(rules_version, str) or not rules_version.isprintable():
        raise ConfigurationError("Manifest `rules_version` must be a string")

    for section in SECTIONS:
        table = data.get(section)
        if isinstance(table, dict):
            for key in (
                "context_mode",
                "max_context_bytes",
                "max_context_tokens",
                "selection_mode",
                "progress_seconds",
                "pins",
                *LIST_FIELDS,
            ):
                if key in table:
                    raise ConfigurationError(f"Place `{key}` before the first TOML section")
    try:
        mode = ContextMode(data.get("context_mode", "full"))
    except (ValueError, TypeError):
        raise ConfigurationError("Manifest `context_mode` must be compact or full") from None
    budget = data.get("max_context_bytes")
    if budget is not None and (type(budget) is not int or budget < 1):
        raise ConfigurationError("Manifest `max_context_bytes` must be a positive integer")
    tokens = data.get("max_context_tokens")
    if tokens is not None and (type(tokens) is not int or tokens < 1):
        raise ConfigurationError("Manifest `max_context_tokens` must be a positive integer")
    interval = data.get("progress_seconds", 60)
    if type(interval) is not int or interval < 1:
        raise ConfigurationError("Manifest `progress_seconds` must be a positive integer")
    try:
        selection = SelectionMode(data.get("selection_mode", "balanced"))
    except (ValueError, TypeError):
        raise ConfigurationError("Invalid selection_mode") from None
    pins = data.get("pins", {})
    if not isinstance(pins, dict) or not all(
        RULE_ID.fullmatch(key) and isinstance(value, str) and VERSION.fullmatch(value)
        for key, value in pins.items()
    ):
        raise ConfigurationError("Use quoted rule IDs and versions in [pins]")

    ides = None
    if "ides" in data:
        raw_ides = _names("ides", data["ides"])
        try:
            ides = list(normalize_ides(raw_ides, default_all=False))
        except ConfigurationError:
            supported = ", ".join(SUPPORTED_IDES)
            raise ConfigurationError(
                f"Manifest `ides` requires at least one agent. Supported values include {supported}"
            ) from None

    return ProjectManifest(
        version=version,
        profile=profile,
        rules_version=rules_version,
        ides=ides,
        language=_as_bool_dict("language", data.get("language", {})),
        backend=_as_bool_dict("backend", data.get("backend", {})),
        data=_as_bool_dict("data", data.get("data", {})),
        messaging=_as_bool_dict("messaging", data.get("messaging", {})),
        security=_as_bool_dict("security", data.get("security", {})),
        frontend=_as_frontend_dict(data.get("frontend", {})),
        ml=_as_bool_dict("ml", data.get("ml", {})),
        infrastructure=_as_bool_dict("infrastructure", data.get("infrastructure", {})),
        extra_profiles=_names("extra_profiles", data.get("extra_profiles", [])),
        include_modules=_names("include_modules", data.get("include_modules", [])),
        exclude_modules=_names("exclude_modules", data.get("exclude_modules", [])),
        context_mode=mode,
        always_modules=_names("always_modules", data.get("always_modules", [])),
        max_context_bytes=budget,
        max_context_tokens=tokens,
        progress_seconds=interval,
        models=_names("models", data.get("models", [])),
        scopes=_names("scopes", data.get("scopes", [])),
        selection_mode=selection,
        pins=pins,
    )


def _document(existing: str | None) -> TOMLDocument:
    if existing is None:
        return tomlkit.document()
    try:
        return tomlkit.parse(existing)
    except (TOMLKitError, ValueError, RecursionError):
        raise ConfigurationError("Existing manifest is invalid TOML") from None


def render_manifest(manifest: ProjectManifest, existing: str | None = None) -> str:
    if manifest.version != 1:
        raise ConfigurationError(f"Unsupported manifest version: {manifest.version}")
    document = _document(existing)
    document["version"] = manifest.version
    document["profile"] = manifest.profile
    document["rules_version"] = manifest.rules_version
    if manifest.selection_mode != SelectionMode.BALANCED or "selection_mode" in document:
        document["selection_mode"] = manifest.selection_mode.value
    if manifest.progress_seconds != 60 or "progress_seconds" in document:
        document["progress_seconds"] = manifest.progress_seconds
    if manifest.max_context_tokens is not None:
        document["max_context_tokens"] = manifest.max_context_tokens
    elif "max_context_tokens" in document:
        del document["max_context_tokens"]
    if document.get("pins", {}) != manifest.pins:
        document["pins"] = manifest.pins
    if manifest.context_mode != ContextMode.FULL or "context_mode" in document:
        document["context_mode"] = manifest.context_mode.value
    if manifest.max_context_bytes is not None:
        document["max_context_bytes"] = manifest.max_context_bytes
    elif "max_context_bytes" in document:
        del document["max_context_bytes"]
    # Replacing an array in tomlkit discards its per-item comments.
    if manifest.ides is not None:
        ides = list(normalize_ides(manifest.ides, default_all=False))
        if document.get("ides") != ides:
            document["ides"] = ides

    for field in LIST_FIELDS:
        values = getattr(manifest, field)
        if document.get(field, []) != values:
            document[field] = list(values)

    for section in SECTIONS:
        values = getattr(manifest, section)
        if not values and section not in document:
            continue
        table = document.get(section)
        if not isinstance(table, dict):
            table = tomlkit.table()
            document[section] = table
        for key, value in values.items():
            table[key] = value
    rendered = tomlkit.dumps(document)
    parse_manifest(rendered)
    return rendered
