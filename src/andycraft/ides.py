from __future__ import annotations

from collections.abc import Iterable

from andycraft.errors import ConfigurationError

IDE_LABELS: dict[str, str] = {
    "codex": "OpenAI Codex",
    "claude": "Claude Code",
    "cursor": "Cursor",
    "copilot": "GitHub Copilot",
    "gemini": "Gemini CLI",
    "opencode": "OpenCode",
    "junie": "JetBrains Junie",
    "antigravity": "Google Antigravity",
    "devin": "Devin CLI",
    "zed": "Zed Agent",
    "cline": "Cline",
}
SUPPORTED_IDES = tuple(IDE_LABELS)
# Keep the original selection for non-interactive init and manifests without `ides`.
DEFAULT_IDES = ("codex", "claude", "cursor", "copilot", "gemini")
AGENTS_MD_IDES = frozenset({"codex", "opencode", "junie", "antigravity", "devin", "zed", "cline"})


def normalize_ides(values: Iterable[str] | None, *, default_all: bool) -> tuple[str, ...]:
    if values is None:
        return DEFAULT_IDES if default_all else ()

    normalized: list[str] = []
    for raw in values:
        value = str(raw).strip().lower()
        if value not in SUPPORTED_IDES:
            supported = ", ".join(SUPPORTED_IDES)
            raise ConfigurationError(f"Unknown IDE: {raw}. Supported values: {supported}")
        if value not in normalized:
            normalized.append(value)

    if not normalized:
        raise ConfigurationError("`ides` selection cannot be empty")
    return tuple(normalized)
