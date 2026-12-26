#!/usr/bin/env python3
"""Drive Turbine.command's menu in a pseudo-terminal, in a throwaway home folder.

    python3 build/test_command.py

Installs for Zed, Claude Code and Ghostty only and leaves the daily update off,
so nothing outside the temporary folder changes, on a Mac included. Standard
library only.
"""
from __future__ import annotations

import fcntl
import json
import os
import pty
import re
import select
import struct
import sys
import tempfile
import termios
import time
from pathlib import Path

COMMAND = Path(__file__).resolve().parent.parent / "Turbine.command"
UP, DOWN, ENTER, SPACE = "\033[A", "\033[B", "\r", " "
ESCAPES = re.compile(r"\033(?:\[[0-9;?]*[A-Za-z]|\][^\007]*\007)")


class Menu:
    def __init__(self, home: Path):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "CLAUDE", "TURBINE", "NO_COLOR"))}
        env |= {"HOME": str(home), "TERM": "xterm-256color", "COLORTERM": "truecolor"}
        self.output = ""
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            os.execve("/bin/bash", ["/bin/bash", str(COMMAND)], env)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))

    def read(self, seconds: float) -> None:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if select.select([self.fd], [], [], 0.05)[0]:
                try:
                    self.output += os.read(self.fd, 65536).decode(errors="ignore")
                except OSError:
                    return

    def wait_for(self, *texts: str, seconds: float = 30) -> str:
        """Wait until one of the texts is on screen, and say which."""
        end = time.monotonic() + seconds
        while True:
            plain = ESCAPES.sub("", self.output)
            for text in texts:
                if text in plain:
                    return text
            if time.monotonic() > end:
                raise SystemExit(f"never saw {texts}. Last output:\n{plain.replace('▀', '')[-1500:]}")
            self.read(0.1)

    def press(self, *keys: str) -> None:
        self.output = ""
        for key in keys:
            self.send(key)
            self.read(0.25)

    def send(self, text: str) -> None:
        try:
            os.write(self.fd, text.encode())
        except OSError:
            raise SystemExit(f"the menu is gone. Last output:\n{ESCAPES.sub('', self.output).replace('▀', '')[-1500:]}") from None

    def finish(self) -> int:
        self.read(1)
        return os.waitstatus_to_exitcode(os.waitpid(self.pid, 0)[1])


def expect(condition: bool, what: str) -> None:
    print(("ok    " if condition else "FAIL  ") + what)
    if not condition:
        sys.exit(1)


def main() -> None:
    # Apple's bash reads the bytes of a character such as ▌ as part of a variable name.
    loose = re.findall(r"\$[A-Za-z_][A-Za-z0-9_]*[^\x00-\x7f]", COMMAND.read_text(encoding="utf-8"))
    expect(not loose, f"variables before Unicode characters are in braces {loose or ''}".rstrip())
    with tempfile.TemporaryDirectory() as folder:
        home = Path(folder)
        settings, zed = home / ".claude/settings.json", home / ".config/zed/themes/turbine.json"
        ghostty = home / ".config/ghostty/themes/Turbine Subsonic"
        settings.parent.mkdir()
        before = {"theme": "light", "model": "keep-me"}
        settings.write_text(json.dumps(before))

        menu = Menu(home)
        menu.wait_for("Not installed yet")
        menu.press(ENTER)
        menu.wait_for("All apps")
        # An arrow key is three bytes, which can arrive apart. Half of one is not Esc.
        menu.output = ""
        for byte in DOWN * 24:
            menu.send(byte)
            time.sleep(0.03 if byte != "[" else 0.15)
        menu.read(1.5)
        expect("Heat-tinted" not in menu.output, "arrow keys that arrive in pieces")
        # Focus starts on the button. Up past it: daily update, switch on, variant,
        # then the apps from the bottom. Clear them all, then tick three.
        mac = sys.platform == "darwin"
        apps = ["Zed", "Claude Code"] + (["Xcode", "Terminal", "iTerm2"] if mac else []) + ["Ghostty", "Warp"]
        menu.press(*[UP] * (24 % (len(apps) + 5)))              # back to the button
        menu.press(UP, SPACE)                                   # no daily update
        menu.press(*[UP] * (len(apps) + 3))                     # "All apps"
        menu.press(SPACE)                                       # everything, then nothing
        if menu.wait_for(f"{len(apps)} of {len(apps)}", "Choose at least one app") != "Choose at least one app":
            menu.press(SPACE)
        menu.wait_for("Choose at least one app")
        for name in apps:
            menu.press(DOWN, *([SPACE] if name in ("Zed", "Claude Code", "Ghostty") else []))
        menu.wait_for("Install for 3 apps")
        menu.press(DOWN, *[DOWN] * 3, ENTER)
        menu.wait_for("Cruising")
        now = json.loads(settings.read_text())
        expect(zed.exists() and ghostty.exists(), "theme files are in place")
        expect(now["theme"] == "custom:turbine-supersonic" and now["model"] == "keep-me", "Claude Code switched, other settings kept")
        expect(len(now["spinnerVerbs"]["verbs"]) > 200, "aviation spinner installed")

        menu.press(ENTER)
        menu.wait_for("Installed")
        menu.press(DOWN, DOWN, ENTER)
        menu.wait_for("graphite, the default")
        menu.press(DOWN, ENTER)
        menu.wait_for("Switched")
        expect(json.loads(settings.read_text())["theme"] == "custom:turbine-subsonic", "variant changed")

        menu.press(ENTER)
        menu.wait_for("Installed")
        menu.press(DOWN, ENTER)                                 # the menu remembers its place
        menu.wait_for("Uninstall from 3 apps")
        menu.press(UP, ENTER)
        menu.wait_for("Engine off")
        expect(not zed.exists() and not ghostty.exists(), "theme files are gone")
        expect(json.loads(settings.read_text()) == before, "Claude Code settings are as they were")
        menu.press("q")
        expect(menu.finish() == 0 and "\033[?1049l" in menu.output and "\033[?25h" in menu.output, "quit cleanly, screen and cursor restored")


if __name__ == "__main__":
    main()
