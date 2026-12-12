"""Build the same in-memory adapter outputs for sync, diagnostics and size estimates."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from andycraft.adapters.claude import render_claude, render_claude_native
from andycraft.adapters.codex import render_codex
from andycraft.adapters.copilot import render_copilot, render_copilot_native
from andycraft.adapters.cursor import render_cursor_native
from andycraft.adapters.gemini import render_gemini
from andycraft.filesystem import read_project_input
from andycraft.ides import AGENTS_MD_IDES
from andycraft.models import ContextMode, EffectiveRules
from andycraft.project import ProjectPaths


@dataclass(frozen=True, slots=True)
class NativeFiles:
    directory: Path
    pattern: str
    files: dict[str, str]


@dataclass(frozen=True, slots=True)
class AdapterOutput:
    agents: tuple[str, ...]
    entry: tuple[Path, str] | None = None
    native: NativeFiles | None = None
    references: tuple[Path, ...] = ()

    @property
    def key(self) -> str:
        if self.agents[0] in AGENTS_MD_IDES:
            return "codex" if "codex" in self.agents else "agents_md"
        return self.agents[0]


def render_adapters(
    paths: ProjectPaths,
    effective: EffectiveRules,
    project_text: str,
    ides: tuple[str, ...],
    mode: ContextMode,
    generated: str,
) -> tuple[AdapterOutput, ...]:
    def existing(path: Path) -> str | None:
        try:
            return read_project_input(paths.root, path)
        except FileNotFoundError:
            return None

    outputs = []
    shared = tuple(ide for ide in ides if ide in AGENTS_MD_IDES)
    references = (paths.generated, paths.project_rules)
    if shared:
        inline = mode == ContextMode.COMPACT
        text = render_codex(
            existing(paths.codex),
            paths.layout,
            generated=generated if inline else None,
            project_text=project_text,
        )
        outputs.append(
            AdapterOutput(shared, (paths.codex, text), references=() if inline else references)
        )
    if "claude" in ides:
        text = render_claude(existing(paths.claude), paths.layout)
        native = NativeFiles(paths.claude_native_dir, "*.md", render_claude_native(effective))
        outputs.append(
            AdapterOutput(("claude",), (paths.claude, text), native, (paths.project_rules,))
        )
    if "gemini" in ides:
        text = render_gemini(existing(paths.gemini), paths.layout)
        outputs.append(AdapterOutput(("gemini",), (paths.gemini, text), references=references))
    if "cursor" in ides:
        native = NativeFiles(
            paths.cursor_rules_dir,
            paths.layout.cursor_pattern,
            render_cursor_native(effective, project_text, paths.layout),
        )
        outputs.append(AdapterOutput(("cursor",), native=native))
    if "copilot" in ides:
        text = render_copilot(existing(paths.copilot), project_text, paths.layout)
        native = NativeFiles(
            paths.copilot_native_dir, "*.instructions.md", render_copilot_native(effective)
        )
        outputs.append(AdapterOutput(("copilot",), (paths.copilot, text), native))
    return tuple(outputs)


@dataclass(frozen=True, slots=True)
class Footprint:
    files: dict[str, int]
    bytes: int
    estimated_tokens: int


def measure_context(
    paths: ProjectPaths,
    outputs: tuple[AdapterOutput, ...],
    generated: str,
    project_text: str,
) -> dict[str, Footprint]:
    """Count each intended input once per target, including explicitly referenced files."""
    result = {}
    for output in outputs:
        contents: dict[Path, str] = {}
        if output.entry:
            path, text = output.entry
            contents[path] = text
        if output.native:
            for name, text in output.native.files.items():
                contents[output.native.directory / name] = text
        for path in output.references:
            contents[path] = generated if path == paths.generated else project_text
        sizes = {
            path.relative_to(paths.root).as_posix(): len(text.encode("utf-8"))
            for path, text in contents.items()
        }
        total = sum(sizes.values())
        for ide in output.agents:
            result[ide] = Footprint(sizes, total, (total + 3) // 4)
    return result
