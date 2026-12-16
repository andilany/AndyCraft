"""Exercise the installed wheel in isolated new and legacy projects."""

import json
import os
import subprocess
import sysconfig
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory


def snapshot(root: Path) -> dict[Path, bytes | None]:
    return {
        path.relative_to(root): path.read_bytes() if path.is_file() else None
        for path in root.rglob("*")
    }


def main() -> None:
    scripts = Path(sysconfig.get_path("scripts"))
    executable = scripts / ("andycraft.exe" if os.name == "nt" else "andycraft")
    if not executable.is_file():
        raise SystemExit("Missing andycraft console entry point")
    with TemporaryDirectory() as directory:
        root = Path(directory) / "new"
        root.mkdir()

        def run(*args: str, cwd: Path = root) -> str:
            # Only the isolated environment's CLI and literal test arguments are used.
            return subprocess.run(  # noqa: S603
                [executable, *args],
                cwd=cwd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                text=True,
                check=True,
                timeout=30,
            ).stdout

        expected = version("andycraft")
        if run("version").strip() != f"AndyCraft {expected}":
            raise SystemExit("Wheel metadata and CLI version differ")
        if not json.loads(run("registry", "validate", "--json"))["valid"]:
            raise SystemExit("Missing or corrupt bundled catalog")
        run("init", "--no-interactive", "--profile", "ai-app", "--ide", "opencode")
        if not (root / "AGENTS.md").is_file():
            raise SystemExit("Missing AGENTS.md")
        run("sync", "--check")
        if json.loads(run("recover", "--dry-run", "--json"))["changed"]:
            raise SystemExit("Completed initialization left an unfinished write")
        run("rules", "enable", "quality.ruff")
        run("rules", "pin", "quality.ruff", "1.0.0")
        if "must use Ruff" not in run("context", "quality.ruff"):
            raise SystemExit("Historical rule is missing in wheel")
        run("rollback")
        run("rules", "disable", "quality.ruff")
        if json.loads(run("update", "--check", "--json"))["changed"]:
            raise SystemExit("Wheel project update is not idempotent")
        if json.loads(run("explain", "--json"))["mode"] != "compact":
            raise SystemExit("New projects must start in compact mode")
        if not isinstance(json.loads(run("facts", "--json")), list):
            raise SystemExit("Expected a JSON array of project facts")
        module = "ml.llm-integrations"
        if module not in run("context") or "# LLM Integrations" not in run("context", module):
            raise SystemExit("Packaged ai-app guidance is unavailable on demand")
        if "# LLM Integrations" in (root / ".andycraft/generated.md").read_text(encoding="utf-8"):
            raise SystemExit("Compact snapshot includes the full LLM integrations rule")
        findings = json.loads(run("doctor", "--json"))
        if [item["code"] for item in findings] != ["project_rules_incomplete"]:
            raise SystemExit("Unexpected diagnostics in initialized project")
        run("uninstall", "--yes")
        if (root / "AGENTS.md").exists() or not (root / ".andycraft/project.md").is_file():
            raise SystemExit("Uninstall failed to preserve the project boundary")

        legacy = Path(directory) / "legacy"
        legacy.mkdir()
        (legacy / ".ai-rules.toml").write_text('profile = "custom"\n', encoding="utf-8")
        instructions = legacy / ".ai-rules/project.md"
        instructions.parent.mkdir()
        original = b"Preserve our API.\r\n"
        instructions.write_bytes(original)
        agents = legacy / "AGENTS.md"
        agents.write_bytes(b"Manual guidance.\n")
        run("sync", cwd=legacy)
        run("sync", "--check", cwd=legacy)
        if json.loads(run("explain", "--json", cwd=legacy))["mode"] != "full":
            raise SystemExit("Legacy manifests must retain full guidance")
        if (
            (legacy / ".andycraft.toml").exists()
            or not (legacy / ".ai-rules/generated.md").is_file()
            or instructions.read_bytes() != original
        ):
            raise SystemExit("Legacy paths or project instructions changed")

        before = snapshot(legacy)
        run("migrate", "--dry-run", cwd=legacy)
        if snapshot(legacy) != before:
            raise SystemExit("Migration preview changed the project")
        run("migrate", "--yes", cwd=legacy)
        run("sync", "--check", cwd=legacy)
        run("sync", cwd=legacy)
        run("doctor", "--strict", cwd=legacy)
        if (
            (legacy / ".ai-rules.toml").exists()
            or instructions.exists()
            or (legacy / ".ai-rules/generated.md").exists()
            or not (legacy / ".andycraft.toml").is_file()
            or not (legacy / ".andycraft/generated.md").is_file()
            or (legacy / ".andycraft/project.md").read_bytes() != original
            or not agents.read_bytes().startswith(b"Manual guidance.\n")
            or json.loads(run("explain", "--json", cwd=legacy))["mode"] != "full"
        ):
            raise SystemExit("Migration changed user guidance, lost full mode or left stale files")
        print(f"Wheel smoke test OK for AndyCraft {expected}")


if __name__ == "__main__":
    main()
