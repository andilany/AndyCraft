"""Build the same in-memory adapter outputs for sync, diagnostics and size estimates."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from andycraft.adapters.antigravity import render_antigravity_native
from andycraft.adapters.claude import render_claude, render_claude_native
from andycraft.adapters.codex import render_codex
from andycraft.adapters.copilot import render_copilot, render_copilot_native
from andycraft.adapters.cursor import render_cursor_native
from andycraft.adapters.gemini import render_gemini
from andycraft.adapters.zed import use_zed_rules
from andycraft.filesystem import input_digest, read_project_input
from andycraft.ides import AGENTS_MD_IDES
from andycraft.models import ContextMode, EffectiveRules
from andycraft.project import ProjectPaths


@dataclass(frozen=True, slots=True)
class NativeFiles:
    directory: Path
    pattern: str
    files: dict[str, str]
    summaries: dict[str, str] | None = None


@dataclass(frozen=True, slots=True)
class AdapterOutput:
    agents: tuple[str, ...]
    entry: tuple[Path, str] | None = None
    native: NativeFiles | None = None
    references: tuple[Path, ...] = ()
    shared_files: tuple[Path, ...] = ()
    entry_digest: str | None = None

    @property
    def key(self) -> str:
        if self.agents in (("antigravity",), ("zed",)):
            return self.agents[0]
        if self.agents[0] in AGENTS_MD_IDES:
            return "codex" if "codex" in self.agents else "agents_md"
        return self.agents[0]


def read_entry(root: Path, path: Path) -> str | None:
    """Keep the original newlines outside managed sections when replacing a block."""
    try:
        return read_project_input(root, path, normalize_newlines=False)
    except FileNotFoundError:
        return None


def render_adapters(
    paths: ProjectPaths,
    effective: EffectiveRules,
    project_text: str,
    ides: tuple[str, ...],
    mode: ContextMode,
    generated: str,
) -> tuple[AdapterOutput, ...]:
    outputs = []
    zed_rules = use_zed_rules(paths, ides)
    shared = tuple(
        ide for ide in ides if ide in AGENTS_MD_IDES and not (zed_rules and ide == "zed")
    )
    references = (paths.generated, paths.project_rules)
    inline = mode == ContextMode.COMPACT
    shared_content = bool(shared) and inline
    agents_file = (paths.codex,) if shared else ()
    for agents, entry in ((shared, paths.codex), (("zed",) if zed_rules else (), paths.zed)):
        if not agents:
            continue
        original = read_entry(paths.root, entry)
        text = render_codex(
            original,
            paths.layout,
            generated=generated if inline else None,
            project_text=project_text,
        )
        outputs.append(
            AdapterOutput(
                agents,
                (entry, text),
                references=() if inline else references,
                entry_digest=input_digest(original),
            )
        )
    if "antigravity" in ides:
        files, summaries = render_antigravity_native(effective, paths.layout)
        native = NativeFiles(
            paths.antigravity_native_dir, paths.layout.antigravity_pattern, files, summaries
        )
        outputs.append(
            AdapterOutput(
                ("antigravity",),
                native=native,
                shared_files=(paths.gemini,) if "gemini" in ides else (),
            )
        )
    if "claude" in ides:
        original = read_entry(paths.root, paths.claude)
        text = render_claude(original, paths.layout, shared=shared_content)
        native = NativeFiles(
            paths.claude_native_dir, "*.md", render_claude_native(effective, shared=shared_content)
        )
        outputs.append(
            AdapterOutput(
                ("claude",),
                (paths.claude, text),
                native,
                agents_file if shared_content else (paths.project_rules,),
                entry_digest=input_digest(original),
            )
        )
    if "gemini" in ides:
        original = read_entry(paths.root, paths.gemini)
        text = render_gemini(original, paths.layout, shared=shared_content)
        outputs.append(
            AdapterOutput(
                ("gemini",),
                (paths.gemini, text),
                references=agents_file if shared_content else references,
                entry_digest=input_digest(original),
            )
        )
    if "cursor" in ides:
        native = NativeFiles(
            paths.cursor_rules_dir,
            paths.layout.cursor_pattern,
            render_cursor_native(effective, project_text, paths.layout, shared=shared_content),
        )
        outputs.append(AdapterOutput(("cursor",), native=native, shared_files=agents_file))
    if "copilot" in ides:
        original = read_entry(paths.root, paths.copilot)
        text = render_copilot(original, project_text, paths.layout, shared=shared_content)
        native = NativeFiles(
            paths.copilot_native_dir,
            "*.instructions.md",
            render_copilot_native(effective, shared=shared_content),
        )
        other_files = tuple(
            path
            for ide, path in (("gemini", paths.gemini), ("claude", paths.claude))
            if ide in ides
        )
        outputs.append(
            AdapterOutput(
                ("copilot",),
                (paths.copilot, text),
                native,
                shared_files=agents_file + other_files,
                entry_digest=input_digest(original),
            )
        )
    return tuple(outputs)


@dataclass(frozen=True, slots=True)
class Footprint:
    files: dict[str, int]
    bytes: int
    estimated_tokens: int
    shared_files: dict[str, int]
    total_bytes: int
    total_estimated_tokens: int


def measure_context(
    paths: ProjectPaths,
    outputs: tuple[AdapterOutput, ...],
    generated: str,
    project_text: str,
) -> dict[str, Footprint]:
    """Count each intended input once per target, including explicitly referenced files."""
    entries = {paths.generated: generated, paths.project_rules: project_text}
    entries.update(dict(output.entry for output in outputs if output.entry))
    per_agent: dict[str, dict[str, int]] = {}
    additional: dict[str, dict[str, int]] = {}
    for output in outputs:
        contents: dict[Path, str] = {}
        if output.entry:
            path, text = output.entry
            contents[path] = text
        if output.native:
            native = output.native
            context = native.files if native.summaries is None else native.summaries
            for name, text in context.items():
                contents[output.native.directory / name] = text
        for path in output.references:
            contents[path] = entries[path]
        sizes = {
            path.relative_to(paths.root).as_posix(): len(text.encode("utf-8"))
            for path, text in contents.items()
        }
        for ide in output.agents:
            per_agent.setdefault(ide, {}).update(sizes)
            for path in output.shared_files:
                name = path.relative_to(paths.root).as_posix()
                additional.setdefault(ide, {})[name] = len(entries[path].encode("utf-8"))
    result = {}
    for ide, sizes in per_agent.items():
        direct = sum(sizes.values())
        shared = additional.get(ide, {})
        total = sum((sizes | shared).values())
        result[ide] = Footprint(sizes, direct, (direct + 3) // 4, shared, total, (total + 3) // 4)
    return result
