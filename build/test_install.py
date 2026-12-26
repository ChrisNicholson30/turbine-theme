#!/usr/bin/env python3
"""Run Turbine.command's commands for every app, in a throwaway home folder.

    python3 build/test_install.py

macOS keeps Terminal's settings and the launchd schedule per user, whatever HOME
says. So `defaults`, `open`, `launchctl` and `osascript` are replaced by small
stand-ins, and nothing outside the temporary folder changes. The stand-in for
`open` behaves like Terminal starting up: it saves its own settings a moment
later, over anything written in between. Needs a Mac. Standard library only.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABEL = "co.cn-design.turbine-theme"
DEFAULT = "Default Window Settings"

STAND_INS = {
    "defaults": """case "$1" in
  read) cat "$FAKE/$3" 2>/dev/null || exit 1 ;;
  write) printf '%s\\n' "$5" > "$FAKE/$3" ;;
  *) exit 64 ;;
esac""",
    "open": """[ -f "$1" ] || exit 1
n=0
while [ "$n" -lt "${STARTUP_SAVES:-0}" ]; do
  n=$((n + 1))
  ( sleep "$((n * 2))"; echo Basic > "$FAKE/Default Window Settings"; echo Basic > "$FAKE/Startup Window Settings" ) >/dev/null 2>&1 &
done""",
    "launchctl": """case "$1" in
  load) touch "$FAKE/loaded" ;;
  unload) rm -f "$FAKE/loaded" ;;
esac""",
    "osascript": "exit 1",
}


@unittest.skipUnless(sys.platform == "darwin", "the commands for Terminal, Xcode and launchd need a Mac")
class Install(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home, self.fake = Path(folder.name) / "home", Path(folder.name) / "fake"
        tools = Path(folder.name) / "bin"
        for path in (self.home / ".claude", self.fake, tools):
            path.mkdir(parents=True)
        for name, body in STAND_INS.items():
            (tools / name).write_text("#!/bin/bash\n" + body + "\n")
            (tools / name).chmod(0o755)
        self.settings = self.home / ".claude/settings.json"
        self.settings.write_text('{"theme":"light"}')
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith(("XDG_", "CLAUDE", "TURBINE", "TERM_PROGRAM"))}
        self.env |= {"HOME": str(self.home), "FAKE": str(self.fake), "PATH": f"{tools}:{os.environ['PATH']}"}

    def run_command(self, *args: str, script: Path = ROOT / "Turbine.command") -> subprocess.CompletedProcess:
        return subprocess.run(["/bin/bash", str(script), *args], env=self.env, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=90)

    def terminal(self) -> str:
        return (self.fake / DEFAULT).read_text().strip()

    def test_every_app_there_and_back(self) -> None:
        (self.fake / DEFAULT).write_text("Pro\n")
        done = self.run_command("install", "--only", "all", "--apply")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertEqual(self.terminal(), "Turbine Supersonic")
        self.assertEqual(json.loads(self.settings.read_text())["theme"], "custom:turbine-supersonic")
        self.assertTrue((self.fake / "loaded").exists(), "the daily update is loaded")

        status = self.run_command("status").stdout
        for app in ("Zed", "Claude Code", "Xcode", "Terminal", "iTerm2", "Ghostty", "Warp", "Daily update"):
            self.assertIn(app, status)
        plist = self.home / f"Library/LaunchAgents/{LABEL}.plist"
        xcode = sorted((self.home / "Library/Developer/Xcode/UserData/FontAndColorThemes").glob("Turbine*"))
        self.assertEqual(len(xcode), 3)
        subprocess.run(["plutil", "-lint", plist, *xcode], check=True, stdout=subprocess.DEVNULL)

        gone = self.run_command("uninstall", script=self.home / ".local/share/turbine-theme/Turbine.command")
        self.assertEqual(gone.returncode, 0, gone.stdout + gone.stderr)
        self.assertEqual(self.terminal(), "Pro")
        self.assertEqual(json.loads(self.settings.read_text()), {"theme": "light"})
        self.assertFalse((self.fake / "loaded").exists(), "the daily update is unloaded")
        self.assertFalse(plist.exists())

    def test_terminal_saving_its_own_settings_as_it_starts(self) -> None:
        self.env["STARTUP_SAVES"] = "1"
        done = self.run_command("install", "--only", "terminal", "--apply", "--no-auto")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        time.sleep(2)                                           # any late save has landed
        self.assertEqual(self.terminal(), "Turbine Supersonic")

    def test_no_success_message_when_the_change_never_holds(self) -> None:
        self.env["STARTUP_SAVES"] = "12"
        done = self.run_command("install", "--only", "terminal", "--apply", "--no-auto")
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("could not switch it", done.stderr)

    def test_the_download_opens_as_an_executable(self) -> None:
        archive = ROOT / "site/assets/Turbine.zip"
        subprocess.run(["ditto", "-xk", archive, self.home / "zip"], check=True)
        self.assertTrue(os.access(self.home / "zip/Turbine.command", os.X_OK))
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(z.read("Turbine.command"), (ROOT / "Turbine.command").read_bytes())


if __name__ == "__main__":
    unittest.main()
