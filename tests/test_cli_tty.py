"""Exercise the actual CLI, key parser and terminal restoration on Linux."""

import os
import re
import select
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from andycraft import __version__

SOURCE = Path(__file__).resolve().parents[1] / "src"
CSI = re.compile(rb"\x1b\[[0-?]*[ -/]*[@-~]")
pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Requires a Linux pseudo-terminal")


@contextmanager
def _terminal(
    project: Path, columns: int, rows: int, *args: str
) -> Iterator[tuple[int, Callable[..., str]]]:
    import termios

    home = project.parent / "home"
    home.mkdir()
    env = {
        "HOME": str(home),
        "PYTHONPATH": str(SOURCE),
        "PYTHONUTF8": "1",
        "TERM": "xterm-256color",
        # A PTY is not a terminal emulator and cannot answer cursor position queries.
        "PROMPT_TOOLKIT_NO_CPR": "1",
    }

    def wait_for(*labels: str) -> str:
        deadline = time.monotonic() + 10
        output = bytearray()
        while True:
            remaining = max(0, deadline - time.monotonic())
            if not select.select([master], [], [], remaining)[0]:
                pytest.fail(f"Missing {labels!r} in terminal output: {output[-1200:]!r}")
            output.extend(os.read(master, 8192))
            # With ONLCR, the PTY turns prompt_toolkit's CRLF into CR CR LF.
            plain = CSI.sub(b"", output).replace(b"\r", b"")
            text = plain.decode("utf-8", errors="replace")
            if all(label in text for label in labels):
                assert not termios.tcgetattr(slave)[3] & termios.ICANON
                return text

    master, slave = os.openpty()
    try:
        termios.tcsetwinsize(slave, (rows, columns))
        original = termios.tcgetattr(slave)
        # The executable, module and optional language flag are fixed by these tests.
        with subprocess.Popen(  # noqa: S603
            [sys.executable, "-B", "-m", "andycraft", *args],
            stdin=slave,
            stdout=slave,
            stderr=slave,
            cwd=project,
            env=env,
        ) as child:
            try:
                yield master, wait_for
                os.write(master, b"q")
                assert child.wait(timeout=5) == 0
            finally:
                if child.poll() is None:
                    child.kill()
        assert termios.tcgetattr(slave) == original
    finally:
        os.close(slave)
        os.close(master)


@pytest.mark.parametrize(("columns", "rows"), [(32, 10), (80, 24)])
def test_bare_cli_cancel_setup_and_exit(tmp_path: Path, columns: int, rows: int) -> None:
    project = tmp_path / "project"
    project.mkdir()
    with _terminal(project, columns, rows) as (master, wait_for):
        home_labels = ("AndyCraft", __version__, "Настроить проект", "Enter", "Esc")
        first = wait_for(*home_labels)
        assert len(first.splitlines()) <= rows
        assert all(len(line) <= columns for line in first.splitlines())
        os.write(master, b"\r")
        wait_for("[ ]", "Пробел", "Esc")
        os.write(master, b"\x1b")
        wait_for(*home_labels)
    assert not list(project.iterdir())


def test_decline_migration_returns_to_legacy_project_menu(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    manifest = project / ".ai-rules.toml"
    original = b'profile = "custom"\nides = ["codex"]\n'
    manifest.write_bytes(original)
    with _terminal(project, 80, 24, "--lang", "en") as (master, wait_for):
        wait_for("Review the migration plan", "Keep the current layout", "Esc")
        os.write(master, b"\r")
        wait_for(".ai-rules.toml -> .andycraft.toml", "Apply these changes?", "No", "Yes", "Esc")
        os.write(master, b"\r")  # Decline via the safe default.
        wait_for("Cancelled", "Check project health", "Migrate to AndyCraft", "Esc")
    assert list(project.iterdir()) == [manifest]
    assert manifest.read_bytes() == original


def test_accept_migration_and_adjust_context(tmp_path: Path) -> None:
    project = tmp_path / "project"
    (project / ".ai-rules").mkdir(parents=True)
    (project / ".ai-rules.toml").write_bytes(b'profile = "custom"\nides = ["codex"]\n')
    (project / ".ai-rules/project.md").write_bytes(b"Keep this file.\r\n")
    with _terminal(project, 80, 24) as (master, wait_for):
        wait_for(".ai-rules.toml", "Посмотреть план перехода", "Esc")
        os.write(master, b"\r")
        wait_for("Применить изменения?", "Нет", "Да", "Esc")
        os.write(master, "д\r".encode())
        wait_for("Переход на AndyCraft завершён", "Настройки проекта", "full", "Esc")
        os.write(master, b"6\r")
        wait_for("Режим контекста", "Закрепить модули", "Esc")
        os.write(master, b"2\r")
        wait_for("compact", "full", "Esc")
        os.write(master, b"\r")
        wait_for("context_mode", "compact", "Применить изменения?", "Esc")
        os.write(master, b"y\r")
        wait_for("Записано файлов", "compact", "Режим контекста", "Esc")
        os.write(master, b"q")
        wait_for("Проверить проект", "Настройки проекта", "compact", "Esc")
    assert not (project / ".ai-rules.toml").exists()
    assert b'context_mode = "compact"' in (project / ".andycraft.toml").read_bytes()
    assert (project / ".andycraft/project.md").read_bytes() == b"Keep this file.\r\n"
