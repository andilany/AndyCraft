"""Select the entry Zed will actually load, without taking over a third-party file."""

from andycraft.errors import ConfigurationError
from andycraft.project import ProjectPaths


def use_zed_rules(paths: ProjectPaths, ides: tuple[str, ...]) -> bool:
    if "zed" not in ides:
        return False
    if paths.zed.exists() or paths.zed.is_symlink():
        return True
    for name in (".cursorrules", ".windsurfrules", ".clinerules", "AGENT.md"):
        if (paths.root / name).is_file():
            raise ConfigurationError(
                f"Zed would load {name} before AGENTS.md. Review those instructions and "
                "create .rules explicitly to keep the project guidance you want."
            )
    # Zed loads the Copilot repository file before AGENTS.md, but never follows its
    # modular instructions. Use the higher-priority .rules entry for this combination.
    return "copilot" in ides or paths.copilot.is_file()
