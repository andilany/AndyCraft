"""Keyboard menus shared by setup and maintenance. Plain streams keep numbered prompts."""

from __future__ import annotations

import os
import sys
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path

import typer
from prompt_toolkit import PromptSession
from prompt_toolkit.application import Application, get_app
from prompt_toolkit.formatted_text import FormattedText
from prompt_toolkit.key_binding import KeyBindings, KeyPressEvent
from prompt_toolkit.keys import Keys
from prompt_toolkit.layout import Layout, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.utils import get_cwidth

from andycraft import __version__
from andycraft.filesystem import WriteScope, apply_writes, plan_write, read_project_input

_language = ContextVar("andycraft_language", default="en")
_CYRILLIC_KEYS = str.maketrans("йолфта", "qjkanf")


def interactive_terminal() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty()


def keyboard_enabled() -> bool:
    return interactive_terminal() and os.environ.get("TERM") != "dumb"


def language_path() -> Path:
    return Path(typer.get_app_dir("andycraft")) / "language"


def saved_language() -> str:
    path = language_path()
    try:
        lang = read_project_input(path.parent, path, max_bytes=8).strip()
    except FileNotFoundError:
        return "ru"
    return lang if lang in {"ru", "en"} else "ru"


def save_language(lang: str) -> None:
    if lang not in {"ru", "en"}:
        raise ValueError("Unsupported language")
    path = language_path()
    saved_language()  # Validate existing input before even planning a write.
    apply_writes(
        [plan_write(path, lang + "\n")],
        dry_run=False,
        scope=WriteScope(path.parent, allowed_exact=frozenset({path})),
    )


def set_language(lang: str) -> None:
    _language.set(lang)


def tr(ru: str, en: str) -> str:
    return ru if _language.get() == "ru" else en


def _fit(text: str, width: int) -> str:
    # Paths and descriptions can contain wide characters or terminal control codes.
    text = "".join(c if c.isprintable() else " " for c in text[: width + 1])
    if get_cwidth(text) <= width:
        return text
    while text and get_cwidth(text) >= width:
        text = text[:-1]
    return text + "…"


@dataclass(slots=True)
class Selector:
    title: str
    labels: list[str]
    home: bool = False
    status: str = ""
    details: list[str] | None = None
    marks: set[int] | None = None
    focus: int = 0
    visible: int = 1

    def frame(self, columns: int, rows: int, *, confirm: bool = False) -> FormattedText:
        width, height = max(1, min(88, columns - 1)), max(3, rows - 1)
        accent = "bold fg:ansicyan"
        lines: list[tuple[str, str]] = []
        if self.home and width >= 48 and height >= 12:
            version = f"v{__version__}  {_language.get().upper()}"
            lines.extend(
                [
                    (accent, "    ▄██▄    AndyCraft".ljust(width - len(version) - 1) + version),
                    ("fg:ansicyan", "   ▟█▘▝█▙   Intelligence meets craftsmanship."),
                    ("fg:ansiblue bold", "  ▟█▀▀▀▀█▙  " + self.title),
                ]
            )
        else:
            title = f"AndyCraft  v{__version__}" if self.home else self.title
            lines.append((accent, "  " + title))
        if self.status and height - len(lines) >= 5:
            lines.append(("", "  " + self.status))
        roomy = height - len(lines) >= 7 and width >= 48
        if roomy:
            lines.append(("dim", "  " + "─" * (width - 4)))
        self.visible = max(1, height - len(lines) - 1 - int(roomy))
        start = max(0, min(self.focus - self.visible // 2, len(self.labels) - self.visible))
        detail_col = max(map(get_cwidth, self.labels), default=0) + 11
        for index in range(start, min(start + self.visible, len(self.labels))):
            selected = index == self.focus
            number = 0 if self.marks is None and index == len(self.labels) - 1 else index + 1
            cursor = "▸" if selected else " "
            prefix = f"  {cursor} {number:>2}  " if width >= 40 else f"{cursor}{number:>2} "
            if self.marks is not None:
                prefix += "[x] " if index in self.marks else "[ ] "
            row = prefix + self.labels[index]
            if self.details and width >= detail_col + 16:
                row += " " * max(2, detail_col - get_cwidth(row)) + self.details[index]
            if selected:
                row += " " * max(0, width - get_cwidth(row))
            lines.append(("bg:ansibrightcyan fg:ansiblack bold" if selected else "", row))
        if roomy:
            lines.append(("dim", "  " + "─" * (width - 4)))
        if confirm:
            hint = tr(
                "↑↓ выбор   д/y да   н/n нет   Enter подтвердить   Esc назад",
                "↑↓ move   Y yes   N no   Enter confirm   Esc back",
            )
            short = tr("↑↓ д/н Enter Esc", "↑↓ Y/N Enter Esc")
        elif self.marks is None:
            hint = tr(
                "↑↓ выбор   Enter открыть   0-9 номер   Esc назад",
                "↑↓ move   Enter open   0-9 number   Esc back",
            )
            if self.home:
                hint = hint.replace("назад", "выход").replace("back", "exit")
            short = "↑↓  Enter  Esc"
        else:
            hint = tr(
                "↑↓   Пробел выбор   A все   N снять   F советы   Enter далее   Esc назад",
                "↑↓   Space toggle   A all   N none   F suggested   Enter next   Esc back",
            )
            short = tr("↑↓ Пробел A/N/F Enter Esc", "↑↓ Space A/N/F Enter Esc")
        lines.append((accent, "  " + (hint if get_cwidth(hint) + 2 <= width else short)))
        color = "NO_COLOR" not in os.environ
        return FormattedText(
            [
                (style if color else "", ("\n" if n else "") + _fit(line, width))
                for n, (style, line) in enumerate(lines)
            ]
        )

    def run(self, *, require_one: bool = False, confirm: bool = False) -> tuple[int, ...] | None:
        bindings = KeyBindings()
        defaults = set(self.marks or ())
        digits = ""

        def render() -> FormattedText:
            size = get_app().output.get_size()
            return self.frame(size.columns, size.rows, confirm=confirm)

        @bindings.add(Keys.Any)
        def handle(event: KeyPressEvent) -> None:
            nonlocal digits
            key = event.key_sequence[-1].key
            letter = event.data.casefold().translate(_CYRILLIC_KEYS)
            count = len(self.labels)
            if letter.isascii() and letter.isdecimal() and len(letter) == 1:
                digits = (digits + letter)[-3:]
                if int(digits) > count:
                    digits = letter
                if 1 <= int(digits) <= count:
                    self.focus = int(digits) - 1
                elif digits == "0" and self.marks is None:
                    self.focus = count - 1
                return
            digits = ""
            if key in (Keys.Escape, Keys.Left) or letter == "q":
                event.app.exit(result=None)
            elif key in (Keys.ControlC, Keys.ControlD):
                event.app.exit(exception=EOFError())
            elif key in (Keys.ControlM, Keys.ControlJ):
                if self.marks is None:
                    event.app.exit(result=(self.focus,))
                elif self.marks or not require_one:
                    event.app.exit(result=tuple(sorted(self.marks)))
                else:
                    self.status = tr("Выберите хотя бы один пункт", "Select at least one item")
            elif key == Keys.Up or letter == "k":
                self.focus = (self.focus - 1) % count
            elif key == Keys.Down or letter == "j":
                self.focus = (self.focus + 1) % count
            elif key == Keys.Home:
                self.focus = 0
            elif key == Keys.End:
                self.focus = count - 1
            elif key == Keys.PageUp:
                self.focus = max(0, self.focus - self.visible)
            elif key == Keys.PageDown:
                self.focus = min(count - 1, self.focus + self.visible)
            elif confirm and letter in {"y", "д", "н", "n"}:
                self.focus = int(letter in {"y", "д"})
            elif self.marks is not None:
                if letter == " ":
                    self.marks.symmetric_difference_update({self.focus})
                elif letter == "a":
                    self.marks = set(range(count))
                elif letter == "n":
                    self.marks.clear()
                elif letter == "f":
                    self.marks = defaults.copy()
                if self.marks:
                    self.status = ""

        control = FormattedTextControl(render, focusable=True, show_cursor=False)
        window = Window(control, dont_extend_height=True, always_hide_cursor=True)
        app: Application[tuple[int, ...] | None] = Application(
            layout=Layout(window),
            key_bindings=bindings,
            erase_when_done=True,
        )
        app.ttimeoutlen = 0.12
        return app.run()


def select(
    title: str,
    actions: dict[str, str],
    *,
    back: str | None = None,
    details: dict[str, str] | None = None,
    status: str = "",
    home: bool = False,
) -> str:
    back = back or (tr("Выход", "Exit") if home else tr("Назад", "Back"))
    options = {**actions, "q": back}
    if keyboard_enabled():
        descriptions = [details.get(k, "") for k in options] if details else None
        picked = Selector(title, list(options.values()), home, status, descriptions).run()
        return tuple(options)[picked[0]] if picked else "q"
    if home:
        typer.secho(f"AndyCraft {__version__}", bold=True, fg="cyan")
    typer.echo(title)
    if status:
        typer.echo(status)
    for index, label in enumerate(actions.values(), start=1):
        typer.echo(f"  {index}. {label}")
    typer.echo(f"  0. {back} (q)")
    while True:
        raw = str(typer.prompt(tr("Выбор", "Select"), default="q")).strip().casefold()
        if raw in {"0", "й"}:
            return "q"
        if raw in options:
            return raw
        if raw.isdecimal() and len(raw) <= 6 and 1 <= int(raw) <= len(actions):
            return tuple(actions)[int(raw) - 1]
        typer.echo(
            tr("Введите номер пункта или q.", "Invalid selection. Enter a number or q."), err=True
        )


def multiselect(
    title: str, labels: list[str], defaults: tuple[int, ...], *, require_one: bool
) -> tuple[int, ...] | None:
    return Selector(title, labels, marks=set(defaults)).run(require_one=require_one)


def ask(message: str, *, default: str = "") -> str:
    """Line input with the same cancel key as keyboard menus."""
    if not keyboard_enabled():
        return str(typer.prompt(message, default=default, show_default=bool(default))).strip()
    bindings = KeyBindings()

    @bindings.add(Keys.Escape)
    def cancel(event: KeyPressEvent) -> None:
        event.app.exit(exception=typer.Abort())

    session: PromptSession[str] = PromptSession(key_bindings=bindings)
    session.app.ttimeoutlen = 0.12
    return session.prompt(message + "  > ", default=default).strip()


def wait_for_back() -> None:
    if keyboard_enabled():
        select(tr("Enter или Esc для возврата", "Press Enter or Esc to return"), {})


def confirm_change(message: str) -> bool:
    if keyboard_enabled():
        labels = [tr("Нет", "No"), tr("Да", "Yes"), tr("Назад", "Back")]
        return Selector(message, labels).run(confirm=True) == (1,)
    answer = str(typer.prompt(message + " [y/N]", default="n", show_default=False))
    return answer.strip().casefold() in {"y", "yes", "д", "да"}
