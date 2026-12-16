"""Verify packaged rules offline. Only an explicit refresh contacts approved pages."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from html.parser import HTMLParser
from http.client import HTTPException, HTTPSConnection
from importlib.resources.abc import Traversable
from pathlib import Path
from urllib.parse import urlsplit

from andycraft.errors import ConfigurationError, SafetyError
from andycraft.filesystem import WriteScope, apply_writes, input_digest, read_project_input
from andycraft.models import PlannedWrite, RuleDocument
from andycraft.resources import resource_path

# Trust is granted to specific pages in a reviewed release, never to links in a project.
_APPROVED = frozenset(
    {
        "https://agents.md/",
        "https://learn.chatgpt.com/docs/agent-configuration/agents-md",
        "https://developers.openai.com/api/docs/guides/latest-model",
        "https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra",
        "https://developers.openai.com/blog/run-long-horizon-tasks-with-codex",
        "https://developers.openai.com/cookbook/examples/gpt-5/codex_prompting_guide",
        "https://code.claude.com/docs/en/memory",
        "https://geminicli.com/docs/cli/gemini-md/",
        "https://antigravity.google/docs/rules/",
        "https://docs.grok.com/build/agents-window/rules",
        "https://zed.dev/docs/ai/instructions",
        "https://docs.github.com/en/copilot/reference/custom-instructions-support",
        "https://www.w3.org/TR/WCAG22/",
    }
)
_LINK = re.compile(r"https://[a-z0-9][a-z0-9.-]*\.[a-z]+(?:/[\w./~+-]*)?(?:#[\w.-]+)?", re.ASCII)
_SHA = re.compile("[0-9a-f]{64}")
_ETAG = re.compile(r'(?:W/)?"[a-zA-Z0-9._+/=-]{1,128}"')
_MODIFIED = re.compile(r"[A-Z][a-z]{2}, \d\d [A-Z][a-z]{2} \d{4} \d\d:\d\d:\d\d GMT", re.ASCII)
_SCHEMA = "andycraft.sources.v1"
MAX_SOURCE_BYTES = 2 * 1024 * 1024


def _checksum(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _text(item: Traversable) -> str:
    if isinstance(item, Path) and (item.is_symlink() or item.is_junction()):
        raise SafetyError("Linked catalog resource")
    return item.read_text(encoding="utf-8").replace("\r\n", "\n").replace("\r", "\n")


def catalog_digest() -> str:
    """Hash exactly the resource paths read by load_rules and load_profiles, with LF."""
    entries: dict[str, str] = {}
    try:
        for folder in resource_path("rules").iterdir():
            if folder.is_dir():
                if isinstance(folder, Path) and (folder.is_symlink() or folder.is_junction()):
                    raise SafetyError("Linked rules folder")
                for item in folder.iterdir():
                    if item.name.endswith(".md"):
                        entries[f"rules/{folder.name}/{item.name}"] = _checksum(_text(item))
        for item in resource_path("profiles").iterdir():
            if item.name.endswith(".toml"):
                entries[f"profiles/{item.name}"] = _checksum(_text(item))
    except (OSError, UnicodeError) as exc:
        raise ConfigurationError("Cannot read catalog resources") from exc
    return _checksum(json.dumps(entries, sort_keys=True, separators=(",", ":")))


def verify_catalog(expected_digest: str | None = None) -> str:
    """An independently obtained digest also protects against replacing the bundled sum."""
    if expected_digest is not None:
        expected_digest = expected_digest.lower()
        if not _SHA.fullmatch(expected_digest):
            raise ConfigurationError("Expected SHA-256 must contain exactly 64 hexadecimal digits.")
    try:
        bundled = _text(resource_path("rules").joinpath("catalog.sha256")).strip()
    except (OSError, UnicodeError) as exc:
        raise ConfigurationError("Cannot read rules/catalog.sha256") from exc
    if not _SHA.fullmatch(bundled):
        raise ConfigurationError("Invalid bundled SHA-256 in rules/catalog.sha256.")
    actual = catalog_digest()
    if actual != bundled:
        raise ConfigurationError("Catalog SHA-256 mismatch with the bundled checksum.")
    if expected_digest is not None and actual != expected_digest:
        raise ConfigurationError("Catalog differs from the external SHA-256. Check the release.")
    return actual


def validate_sources(rules: Mapping[str, RuleDocument]) -> None:
    for rule in rules.values():
        for url in rule.sources:
            if not _LINK.fullmatch(url):
                raise ConfigurationError(f"Unsafe source URL in {rule.id}")
            if rule.source_type == "official" and url.partition("#")[0] not in _APPROVED:
                raise ConfigurationError(f"Unapproved official source in {rule.id}")


class _Page(HTMLParser):
    """Discard scripts, attributes, comments and styling before hashing visible text."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.ignore: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if not self.ignore and tag in {"script", "style", "svg", "noscript"}:
            self.ignore = tag

    def handle_endtag(self, tag: str) -> None:
        if tag == self.ignore:
            self.ignore = None

    def handle_data(self, data: str) -> None:
        if not self.ignore:
            self.parts.append(data)


def _normalize(data: bytes, mime: str) -> str:
    if len(data) > MAX_SOURCE_BYTES or b"\0" in data:
        raise ValueError("Invalid source body")
    text = data.decode("utf-8-sig")
    if mime == "text/html":
        page = _Page()
        page.feed(text)
        page.close()
        text = " ".join(page.parts)
    elif mime not in {"text/plain", "text/markdown"}:
        raise ValueError("Unsupported source format")
    normalized = " ".join(text.split())
    if not normalized:
        raise ValueError("Empty source")
    return _checksum(normalized)


type Snapshot = dict[str, str]


def _fetch(url: str, previous: Snapshot) -> Snapshot:
    if url not in _APPROVED:
        raise SafetyError("Unapproved source")
    target = urlsplit(url)
    headers = {"Accept-Encoding": "identity", "User-Agent": "AndyCraft/registry"}
    if previous.get("etag"):
        headers["If-None-Match"] = previous["etag"]
    if previous.get("last_modified"):
        headers["If-Modified-Since"] = previous["last_modified"]
    connection = HTTPSConnection(target.netloc, timeout=10)
    try:
        connection.request("GET", target.path, headers=headers)
        response = connection.getresponse()
        if response.status == 304 and previous:
            return previous
        # Do not follow Location headers or decompress attacker-controlled archives.
        if (
            response.status != 200
            or response.getheader("Content-Encoding", "identity") != "identity"
        ):
            raise ValueError("Source unavailable")
        mime = response.getheader("Content-Type", "").partition(";")[0].strip().lower()
        data = response.read(MAX_SOURCE_BYTES + 1)
        length = response.getheader("Content-Length")
        if length is not None and int(length) != len(data):
            raise ValueError("Incomplete source")
        digest = _normalize(data, mime)
        etag = response.getheader("ETag", "")
        modified = response.getheader("Last-Modified", "")
        return {
            "sha256": digest,
            "etag": etag if _ETAG.fullmatch(etag) else "",
            "last_modified": modified if _MODIFIED.fullmatch(modified) else "",
        }
    finally:
        connection.close()


def _read(root: Path, path: Path) -> str | None:
    try:
        return read_project_input(root, path, max_bytes=1024 * 1024, normalize_newlines=False)
    except FileNotFoundError:
        return None
    except UnicodeError as exc:
        raise ConfigurationError("Invalid source registry encoding") from exc


def _snapshots(raw: str | None) -> dict[str, Snapshot]:
    if raw is None:
        return {}
    try:
        state = json.loads(raw)
        if set(state) != {"schema", "sources"} or state["schema"] != _SCHEMA:
            raise ValueError("Unexpected source index")
        snapshots: dict[str, Snapshot] = state["sources"]
        if not isinstance(snapshots, dict):
            raise ValueError("Expected snapshots")
        for url, entry in snapshots.items():
            if (
                url not in _APPROVED
                or set(entry) != {"sha256", "etag", "last_modified"}
                or not _SHA.fullmatch(entry["sha256"])
                or (entry["etag"] != "" and not _ETAG.fullmatch(entry["etag"]))
                or (
                    entry["last_modified"] != "" and not _MODIFIED.fullmatch(entry["last_modified"])
                )
            ):
                raise ValueError("Invalid source cache")
        return snapshots
    except (KeyError, TypeError, ValueError, RecursionError) as exc:
        raise ConfigurationError("Invalid source index, inspect .andycraft/registry") from exc


def _marker(body: str) -> str:
    return f"<!-- andycraft:review sha256={_checksum(body)} -->"


def refresh_sources(
    root: Path, rules: Mapping[str, RuleDocument], *, dry_run: bool = False
) -> dict[str, object]:
    """Record observations only. Never import remote instructions or mutate rule status."""
    validate_sources(rules)
    folder = root / ".andycraft" / "registry"
    index = folder / "sources.json"
    review = folder / "review.md"
    old_index, old_review = _read(root, index), _read(root, review)
    snapshots = _snapshots(old_index)
    if old_review is not None:
        marker, _, body = old_review.replace("\r\n", "\n").partition("\n")
        if marker != _marker(body):
            raise SafetyError("Preserve local edits to .andycraft/registry/review.md first")

    linked: dict[str, set[str]] = {}
    for rule in rules.values():
        if rule.source_type == "official":
            for url in rule.sources:
                linked.setdefault(url.partition("#")[0], set()).add(rule.id)
    baseline: list[str] = []
    unavailable: list[str] = []
    changed: list[str] = []
    unchanged: list[str] = []
    affected: set[str] = set()
    summary = [
        "# Official source review",
        "",
        "Check each linked page against the cited rules. A new hash alone proves no change",
        "in guidance. Approve an observation separately from editing and releasing a rule.",
        "",
    ]
    for url, ids in sorted(linked.items()):
        previous = snapshots.get(url, {})
        try:
            current = _fetch(url, previous)
        except (HTTPException, OSError, ValueError):
            unavailable.append(url)
            continue
        snapshots[url] = current
        if current["sha256"] == previous.get("sha256"):
            unchanged.append(url)
            continue
        if previous:
            changed.append(url)
            affected.update(ids)
        else:
            baseline.append(url)
        label = "Changed" if previous else "Initial baseline"
        summary.extend(
            [
                f"## {label} · <{url}>",
                "",
                ", ".join(sorted(ids)),
                "",
                "```diff",
                "- " + previous.get("sha256", "(no baseline)"),
                "+ " + current["sha256"],
                "```",
                "",
            ]
        )
    proposals = []
    for rule_id in sorted(affected):
        rule = rules[rule_id]
        proposals.append(
            {
                "id": rule.id,
                "version": rule.version,
                "status": rule.status,
                "action": "review_required",
                "harnesses": rule.supported_harnesses,
                "models": rule.supported_models,
                "conflicts": rule.conflicts,
                "dependencies": rule.dependencies,
            }
        )
        summary.extend(
            [
                f"- [ ] `{rule.id}` v{rule.version} ({rule.status}) → review_required?",
                f"  Check harnesses {', '.join(rule.supported_harnesses) or 'all'}",
                f"  and models {', '.join(rule.supported_models) or 'all'}.",
                f"  Declared conflicts {', '.join(rule.conflicts) or 'none'}.",
                f"  Dependencies {', '.join(rule.dependencies) or 'none'}.",
            ]
        )
    if snapshots:
        if _read(root, index) != old_index or _read(root, review) != old_review:
            raise SafetyError("Source index or review changed during refresh")
        body = "\n".join(summary) + "\n"
        content = _marker(body) + "\n" + body if baseline or changed else old_review
        data = (
            json.dumps({"schema": _SCHEMA, "sources": snapshots}, sort_keys=True, indent=2) + "\n"
        )
        writes = []
        if content:
            writes.append(
                PlannedWrite(review, content, content != old_review, input_digest(old_review))
            )
        writes.append(PlannedWrite(index, data, data != old_index, input_digest(old_index)))
        apply_writes(
            writes,
            dry_run=dry_run,
            scope=WriteScope(root, allowed_exact=frozenset({index, review})),
        )
    return {
        "baseline": baseline,
        "changed": changed,
        "unavailable": unavailable,
        "unchanged": unchanged,
        "affected_rules": sorted(affected),
        "proposals": proposals,
    }
