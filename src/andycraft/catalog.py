from __future__ import annotations

from dataclasses import dataclass

from andycraft.ides import IDE_LABELS
from andycraft.precedence import validate_catalog_integrity
from andycraft.profiles import load_profiles
from andycraft.rules import load_rules


@dataclass(frozen=True, slots=True)
class CatalogEntry:
    kind: str
    id: str
    description: str


def catalog_entries(query: str) -> list[CatalogEntry]:
    profiles = load_profiles(validate_modules=False)
    rules = load_rules()
    validate_catalog_integrity(profiles, rules)
    entries = [
        *(CatalogEntry("agent", key, label) for key, label in IDE_LABELS.items()),
        *(CatalogEntry("profile", item.name, item.description) for item in profiles.values()),
        *(CatalogEntry("rule", rule.id, rule.title) for rule in rules.values()),
    ]
    match = query.strip().casefold()
    return [
        item for item in entries
        if match in item.id.casefold() or match in item.description.casefold()
    ]
