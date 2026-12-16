from __future__ import annotations

from andycraft.errors import ConfigurationError

START = "<!-- andycraft:start -->"
END = "<!-- andycraft:end -->"
OWNER = "<!-- andycraft:owned -->"
_LEGACY_START = "<!-- ai-engineering-rules:start -->"
_LEGACY_END = "<!-- ai-engineering-rules:end -->"
_LEGACY_OWNER = "<!-- ai-engineering-rules:owned -->"


def is_owned_rule(content: str | None) -> bool:
    if not content:
        return False
    # Claude and legacy files start with the marker. Cursor and Copilot may
    # put YAML frontmatter first. A marker quoted in the body grants no ownership.
    content = content.replace("\r\n", "\n")
    if content.startswith("---\n"):
        content = content.partition("\n---\n")[2].lstrip("\n")
    return content.partition("\n")[0] in (OWNER, _LEGACY_OWNER)


def _block_span(existing: str) -> tuple[int, int] | None:
    span = None
    for opening, closing in ((START, END), (_LEGACY_START, _LEGACY_END)):
        start = existing.find(opening)
        end = existing.find(closing)
        if start == end == -1:
            continue
        lines = existing.replace("\r\n", "\n").split("\n")
        if (
            span is not None
            or opening not in lines
            or closing not in lines
            or end < start
            or existing.count(opening) != 1
            or existing.count(closing) != 1
        ):
            raise ConfigurationError("Invalid AndyCraft managed block markers")
        after = end + len(closing)
        if existing.startswith("\r\n", after):
            after += 2
        elif existing.startswith("\n", after):
            after += 1
        span = start, after
    return span


def _block(generated: str) -> str:
    if any(marker in generated for marker in (START, END, _LEGACY_START, _LEGACY_END)):
        raise ConfigurationError("Generated content contains reserved AndyCraft block markers")
    body = generated.strip("\n")
    return f"{START}\n{body}\n{END}\n"


def upsert_managed_block(existing: str, generated: str) -> str:
    span = _block_span(existing)
    block = _block(generated)
    if span is None:
        if not existing:
            return block
        prefix = existing if existing.endswith("\n") else existing + "\n"
        return prefix + block
    start, end_after = span
    return existing[:start] + block + existing[end_after:]


def managed_block(existing: str) -> str | None:
    span = _block_span(existing)
    if span is None:
        return None
    return existing[span[0]:span[1]]


def remove_managed_block(existing: str) -> str:
    span = _block_span(existing)
    if span is None:
        return existing
    start, end_after = span
    return existing[:start] + existing[end_after:]
