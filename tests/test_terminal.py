import os
from pathlib import Path

import pytest
from prompt_toolkit.application import create_app_session
from prompt_toolkit.formatted_text import to_plain_text
from prompt_toolkit.input import create_pipe_input
from prompt_toolkit.output import DummyOutput
from prompt_toolkit.utils import get_cwidth

from andycraft import __version__, terminal
from andycraft.errors import SafetyError


@pytest.mark.parametrize("width, height", [(80, 24), (32, 10), (16, 5)])
def test_menu_fits_available_space(width, height, monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    menu = terminal.Selector(
        "AndyCraft",
        [f"Test {n}" for n in range(25)],
        home=True,
        status="🧪 Проект  模块\n\x1b[2J",
        details=["Description"] * 25,
    )
    menu.focus = 22
    fragments = menu.frame(width, height)
    text = to_plain_text(fragments)
    lines = text.splitlines()
    assert len(lines) < height
    assert all(get_cwidth(line) < width for line in lines)
    assert "Test 22" in text
    assert "\x1b" not in text
    assert all(not style for style, _ in fragments)
    if width >= 32:
        assert "AndyCraft" in text and __version__ in text
        assert "Enter" in text and "Esc" in text
    if width >= 80:
        assert "Description" in text and "▄██▄" in text


@pytest.mark.parametrize(
    "keys,expected",
    [
        ("\x1b[B\r", "b"),
        ("2\r", "b"),
        ("0\r", "q"),
        ("й", "q"),
        ("j\r", "b"),
        ("3k\r", "b"),
        ("\x1b[F\r", "q"),
        ("\x1b[B\x1b[H\r", "a"),
        ("\x1b", "q"),
    ],
)
def test_keyboard_selector(keys, expected, monkeypatch):
    monkeypatch.setattr(terminal, "keyboard_enabled", lambda: True)
    with create_pipe_input() as inp, create_app_session(input=inp, output=DummyOutput()):
        inp.send_text(keys)
        assert terminal.select("Title", {"a": "First", "b": "Second", "c": "Third"}) == expected


@pytest.mark.parametrize(
    "keys,expected",
    [
        ("n j \r", (0, 1)),
        ("a\r", (0, 1, 2)),
        ("naf\r", (2,)),
        ("q", None),
        ("n\r \r", (0,)),
    ],
)
def test_multiselect_keyboard_and_required_guard(keys, expected):
    with create_pipe_input() as inp, create_app_session(input=inp, output=DummyOutput()):
        inp.send_text(keys)
        assert terminal.multiselect("Pick", ["A", "B", "C"], (2,), require_one=True) == expected


def test_language_setting_is_user_owned_and_safe(tmp_path: Path, monkeypatch):
    setting = tmp_path / "settings" / "language"
    monkeypatch.setattr(terminal, "language_path", lambda: setting)
    assert terminal.saved_language() == "ru"
    assert not setting.parent.exists()
    terminal.save_language("en")
    assert terminal.saved_language() == "en"
    with pytest.raises(ValueError):
        terminal.save_language("de")
    other = tmp_path / "other"
    other.write_bytes(b"ru\n")
    setting.unlink()
    os.symlink(other, setting)
    with pytest.raises(SafetyError):
        terminal.save_language("en")
    assert other.read_bytes() == b"ru\n"
