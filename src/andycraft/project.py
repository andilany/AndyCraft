from __future__ import annotations

from dataclasses import InitVar, dataclass, field
from pathlib import Path

from andycraft.errors import ConfigurationError


@dataclass(frozen=True, slots=True)
class ProjectLayout:
    directory: str
    native_name: str

    @property
    def manifest(self) -> str:
        return f"{self.directory}.toml"

    @property
    def project_file(self) -> str:
        return f"{self.directory}/project.md"

    @property
    def cursor_pattern(self) -> str:
        return f"{self.native_name}-*.mdc"


CURRENT = ProjectLayout(".andycraft", "andycraft")
LEGACY = ProjectLayout(".ai-rules", "airules")


def _detect_layout(root: Path) -> ProjectLayout:
    # Uninstall keeps project.md by default. Reuse it even without a manifest.
    def evidence(layout: ProjectLayout) -> str | None:
        for name in (layout.manifest, layout.project_file):
            if (root / name).is_file():
                return name
        return None

    current = evidence(CURRENT)
    legacy = evidence(LEGACY)
    if current and legacy:
        raise ConfigurationError(f"Found both {current} and {legacy}. Use a single project layout.")
    return LEGACY if legacy else CURRENT


@dataclass(frozen=True, slots=True)
class ProjectPaths:
    root: Path
    target_layout: InitVar[ProjectLayout | None] = None
    layout: ProjectLayout = field(init=False)

    def __post_init__(self, target_layout: ProjectLayout | None) -> None:
        object.__setattr__(self, "layout", target_layout or _detect_layout(self.root))

    @property
    def manifest(self) -> Path:
        return self.root / self.layout.manifest

    @property
    def rules_dir(self) -> Path:
        return self.root / self.layout.directory

    @property
    def generated(self) -> Path:
        return self.rules_dir / "generated.md"

    @property
    def project_rules(self) -> Path:
        return self.rules_dir / "project.md"

    @property
    def codex(self) -> Path:
        return self.root / "AGENTS.md"

    @property
    def claude(self) -> Path:
        return self.root / "CLAUDE.md"

    @property
    def claude_native_dir(self) -> Path:
        return self.root / ".claude" / "rules" / self.layout.native_name

    @property
    def gemini(self) -> Path:
        return self.root / "GEMINI.md"

    @property
    def legacy_cursor_rule(self) -> Path:
        return self.root / ".cursor" / "rules" / "engineering.mdc"

    @property
    def cursor_rules_dir(self) -> Path:
        return self.root / ".cursor" / "rules"

    @property
    def copilot(self) -> Path:
        return self.root / ".github" / "copilot-instructions.md"

    @property
    def copilot_native_dir(self) -> Path:
        return self.root / ".github" / "instructions" / self.layout.native_name


def find_project_root(start: Path) -> Path:
    current = start.resolve()
    if current.is_file():
        current = current.parent
    for candidate in (current, *current.parents):
        if (
            (candidate / CURRENT.manifest).is_file()
            or (candidate / LEGACY.manifest).is_file()
            or (candidate / ".git").exists()
        ):
            return candidate
    return current
