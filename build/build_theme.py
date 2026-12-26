#!/usr/bin/env python3
"""Turbine: one token source, every tool.

Generates the Zed theme family and every port (Claude Code, Xcode, Terminal.app,
iTerm2, Ghostty, Warp) from build/tokens.py. No colour is hand-picked per key or
per tool; change a token and the whole suite moves together.

Usage:
    python3 build/build_theme.py             # write themes/ and ports/, refresh the site and Turbine.command
    python3 build/build_theme.py --check     # fail if any committed file differs from the generator
    python3 build/build_theme.py --report    # write docs/contrast.md; gate on WCAG AA and colour vision
    python3 build/build_theme.py --strict --out FILE   # Zed file with only the pinned v0.2.0 keys

Key lists:
    build/schema_keys.txt         every key in Zed's current ThemeStyleContent,
                                  extracted from crates/settings_content/src/theme.rs
    build/schema_keys_v0.2.0.txt  the published v0.2.0 schema

No dependencies beyond the Python standard library.
"""
from __future__ import annotations

import argparse
import io
import itertools
import json
import sys
import zipfile
from pathlib import Path

import ports
from color import composite, contrast, delta
from tokens import AUTHOR, FAMILY, TOKENS, VARIANTS

ROOT = Path(__file__).resolve().parent.parent
REPORT_PATH = ROOT / "docs" / "contrast.md"
SITE_PATH = ROOT / "site" / "index.html"
COMMAND_PATH = ROOT / "Turbine.command"
ZIP_PATH = ROOT / "site" / "assets" / "Turbine.zip"
VERBS_PATH = ROOT / "ports" / "claude-code" / "spinner-verbs.json"
KEYS_CURRENT = ROOT / "build" / "schema_keys.txt"
KEYS_V020 = ROOT / "build" / "schema_keys_v0.2.0.txt"
SCHEMA_URL = "https://zed.dev/schema/themes/v0.2.0.json"

TRANSPARENT = "#00000000"

# Alpha steps (0-255). Named so the intent survives in the key map.
A_WASH = 0x12     #  7 %  hollow diff rows
A_TINT = 0x1F     # 12 %  filled diff rows, status tints
A_SOFT = 0x26     # 15 %  highlighted line, conflict regions
A_MARK = 0x33     # 20 %  document highlights, drop target, debugger line, vim pills
A_SELECT = 0x40   # 25 %  UI text selection, remote cursors
A_WORD = 0x59     # 35 %  word-level diff marks
A_EDGE = 0x5C     # 36 %  hollow diff borders
A_LINE = 0x66     # 40 %  status borders, active search match, minimap thumb at rest
A_DRAG = 0x99     # 60 %  minimap thumb hovered
A_HELD = 0xB3     # 70 %  minimap thumb dragged

# ---------------------------------------------------------------------------
# 1. Zed key map. A value is a token name, a (token, alpha) pair, or a literal.
# ---------------------------------------------------------------------------

Value = str | tuple[str, int]

STYLE_KEYS: list[tuple[str, Value]] = [
    # Base, text and icons
    ("background", "bg"),
    ("background.appearance", "opaque"),
    ("surface.background", "surface"),
    ("elevated_surface.background", "elevated"),
    ("border", "border"),
    ("border.variant", "border"),
    ("border.focused", "flame"),
    ("border.selected", "flame"),
    ("border.transparent", TRANSPARENT),
    ("border.disabled", "border"),
    ("text", "text"),
    ("text.muted", "muted"),
    ("text.placeholder", "ghost"),
    ("text.disabled", "disabled"),
    ("text.accent", "flame"),
    ("icon", "text"),
    ("icon.muted", "muted"),
    ("icon.placeholder", "ghost"),
    ("icon.disabled", "disabled"),
    ("icon.accent", "flame"),
    ("link_text.hover", "blue"),
    # Interactive elements: rest, hover `border`, active `border_hi`, selected `sel`
    ("element.background", "surface"),
    ("element.hover", "border"),
    ("element.active", "border_hi"),
    ("element.selected", "sel"),
    ("element.disabled", "surface"),
    ("element.selection_background", ("blue", A_SELECT)),
    ("ghost_element.background", TRANSPARENT),
    ("ghost_element.hover", "border"),
    ("ghost_element.active", "border_hi"),
    ("ghost_element.selected", "sel"),
    ("ghost_element.disabled", TRANSPARENT),
    ("drop_target.background", ("flame", A_MARK)),
    ("drop_target.border", "flame"),
    # Workspace chrome
    ("title_bar.background", "surface"),
    ("title_bar.inactive_background", "bg"),
    ("status_bar.background", "surface"),
    ("toolbar.background", "bg"),
    ("tab_bar.background", "surface"),
    ("tab.active_background", "bg"),
    ("tab.inactive_background", "surface"),
    ("panel.background", "surface"),
    ("panel.overlay_background", "surface"),
    ("panel.overlay_hover", "border"),
    ("panel.focused_border", "flame"),
    ("panel.indent_guide", "border"),
    ("panel.indent_guide_active", "border_hi"),
    ("panel.indent_guide_hover", "border_hi"),
    ("pane.focused_border", "flame"),
    ("pane_group.border", "border"),
    ("scrollbar.thumb.background", ("border_hi", A_DRAG)),
    ("scrollbar.thumb.hover_background", "border_hi"),
    ("scrollbar.thumb.active_background", "disabled"),
    ("scrollbar.thumb.border", TRANSPARENT),
    ("scrollbar.track.background", TRANSPARENT),
    ("scrollbar.track.border", TRANSPARENT),
    ("minimap.thumb.background", ("border_hi", A_LINE)),
    ("minimap.thumb.hover_background", ("border_hi", A_DRAG)),
    ("minimap.thumb.active_background", ("border_hi", A_HELD)),
    ("minimap.thumb.border", "border_hi"),
    # Passive matches are cool; the one you are on is hot.
    ("search.match_background", ("blue", A_MARK)),
    ("search.active_match_background", ("flame", A_LINE)),
    ("debugger.accent", "red"),
    # Editor surface
    ("editor.foreground", "text"),
    ("editor.background", "bg"),
    ("editor.gutter.background", "bg"),
    ("editor.subheader.background", "surface"),
    ("editor.active_line.background", "active_ln"),
    ("editor.highlighted_line.background", ("blue", A_SOFT)),
    ("editor.debugger_active_line.background", ("amber", A_MARK)),
    ("editor.line_number", "ghost"),
    ("editor.active_line_number", "flame"),
    ("editor.hover_line_number", "text"),
    ("editor.invisible", "disabled"),
    ("editor.wrap_guide", "border"),
    ("editor.active_wrap_guide", "border_hi"),
    ("editor.indent_guide", "border"),
    ("editor.indent_guide_active", "border_hi"),
    ("editor.document_highlight.read_background", ("ice", A_SOFT)),
    ("editor.document_highlight.write_background", ("straw", A_MARK)),
    ("editor.document_highlight.bracket_background", ("ice", A_MARK)),
    ("editor.code_lens.foreground", "ghost"),
    ("editor.diff_hunk.added.background", ("green", A_TINT)),
    ("editor.diff_hunk.added.hollow_background", ("green", A_WASH)),
    ("editor.diff_hunk.added.hollow_border", ("green", A_EDGE)),
    ("editor.diff_hunk.deleted.background", ("red", A_TINT)),
    ("editor.diff_hunk.deleted.hollow_background", ("red", A_WASH)),
    ("editor.diff_hunk.deleted.hollow_border", ("red", A_EDGE)),
    # Version control
    ("version_control.added", "green"),
    ("version_control.deleted", "red"),
    ("version_control.modified", "blue"),
    ("version_control.renamed", "ice"),
    ("version_control.conflict", "amber"),
    ("version_control.ignored", "disabled"),
    ("version_control.word_added", ("green", A_WORD)),
    ("version_control.word_deleted", ("red", A_WORD)),
    ("version_control.conflict_marker.ours", ("green", A_SOFT)),
    ("version_control.conflict_marker.theirs", ("blue", A_SOFT)),
]

# Vim mode indicator: a tinted pill per mode, always with `text` on it. Insert
# is the only hot one: the burner is lit when keystrokes land in the file.
VIM_MODES: list[tuple[str, str]] = [
    ("normal", "blue"),
    ("insert", "flame"),
    ("replace", "red"),
    ("visual", "violet"),
    ("visual_line", "violet"),
    ("visual_block", "violet"),
    ("helix_normal", "blue"),
    ("helix_select", "violet"),
]
VIM_EXTRA: list[tuple[str, Value]] = [
    ("vim.yank.background", ("straw", A_SELECT)),
    ("vim.helix_jump_label.foreground", "flame"),
]

# Status roles expand to key, key.background (hue at 12 %) and key.border (40 %).
STATUS_ROLES: list[tuple[str, str]] = [
    ("conflict", "amber"),
    ("created", "green"),
    ("deleted", "red"),
    ("error", "red"),
    ("hidden", "disabled"),
    ("hint", "ghost"),
    ("ignored", "disabled"),
    ("info", "blue"),
    ("modified", "blue"),
    ("predictive", "ghost"),
    ("renamed", "ice"),
    ("success", "green"),
    ("unreachable", "disabled"),
    ("warning", "amber"),
]

# ANSI slots come from ports.ansi(), so Zed's terminal and every other terminal
# are the same sixteen colours by construction. `dim` reuses the normal hue.
ANSI_NAMES = ("black", "red", "green", "yellow", "blue", "magenta", "cyan", "white")


def terminal_keys() -> list[tuple[str, Value]]:
    keys: list[tuple[str, Value]] = [
        ("terminal.background", "bg"),
        ("terminal.foreground", "text"),
        ("terminal.bright_foreground", "text"),
        ("terminal.dim_foreground", "muted"),
        ("terminal.ansi.background", "bg"),
    ]
    normal, bright = ports.ANSI[:8], ports.ANSI[8:]
    for name, n, b in zip(ANSI_NAMES, normal, bright):
        dim = {"black": "disabled", "white": "ghost"}.get(name, n)
        keys += [(f"terminal.ansi.{name}", n), (f"terminal.ansi.bright_{name}", b), (f"terminal.ansi.dim_{name}", dim)]
    return keys


# ---------------------------------------------------------------------------
# 2. Syntax. (token, font_style, font_weight)
#    Zed falls back from `a.b.c` to `a.b` to `a`, so only departures are listed.
# ---------------------------------------------------------------------------

Style = tuple[str, str | None, int | None]

SYNTAX: dict[str, Style] = {
    # Cool: structure
    "keyword": ("violet", None, None),
    "keyword.import": ("violet", None, None),
    "preproc": ("violet", None, None),
    "tag": ("violet", None, None),
    "selector": ("violet", None, None),
    "variable.special": ("violet", "italic", None),
    "variable.builtin": ("violet", "italic", None),
    "function": ("blue", None, None),
    "function.method": ("blue", None, None),
    "function.definition": ("blue", None, None),
    "type": ("ice", None, None),
    "constructor": ("ice", None, None),
    "enum": ("ice", None, None),
    "concept": ("ice", None, None),
    "tag.component.jsx": ("ice", None, None),
    "property.json_key": ("ice", None, None),
    # Hot: data
    "string": ("straw", None, None),
    "text.literal": ("straw", None, None),
    "number": ("copper", None, None),
    "boolean": ("copper", None, None),
    "constant": ("copper", None, None),
    "variant": ("copper", None, None),
    "string.escape": ("rose", None, None),
    "string.regex": ("rose", None, None),
    "string.special": ("rose", None, None),
    "string.special.symbol": ("copper", None, None),
    "punctuation.special": ("rose", None, None),
    "function.special": ("rose", None, None),
    "function.decorator": ("rose", None, None),
    "attribute": ("rose", None, None),
    "label": ("rose", None, None),
    "lifetime": ("rose", None, None),
    "selector.pseudo": ("rose", None, None),
    # Bare metal: names, plumbing, prose
    "variable": ("text", None, None),
    "variable.parameter": ("text", None, None),
    "property": ("text", None, None),
    "namespace": ("text", None, None),
    "module": ("text", None, None),
    "embedded": ("text", None, None),
    "primary": ("text", None, None),
    "operator": ("muted", None, None),
    "punctuation": ("muted", None, None),
    "punctuation.bracket": ("muted", None, None),
    "punctuation.delimiter": ("muted", None, None),
    "punctuation.markup": ("muted", None, None),
    "punctuation.list_marker": ("copper", None, None),
    "comment": ("ghost", "italic", None),
    "comment.doc": ("muted", "italic", None),
    "string.doc": ("muted", "italic", None),
    "hint": ("ghost", "italic", None),
    "predictive": ("ghost", "italic", None),
    # Markup and diffs
    "title": ("blue", None, 700),
    "emphasis": ("text", "italic", None),
    "emphasis.strong": ("text", None, 700),
    "link_text": ("blue", None, None),
    "link_uri": ("ice", None, None),
    "diff.plus": ("green", None, None),
    "diff.minus": ("red", None, None),
}

# Player 0 is you: the flame. Collaborators are cool first, then hot.
PLAYER_SLOTS = ["flame", "blue", "violet", "ice", "rose", "straw", "green", "copper"]

# Rainbow brackets and indent guides walk the oxide sequence.
ACCENT_ORDER = ["violet", "blue", "ice", "straw", "copper", "rose"]


# ---------------------------------------------------------------------------
# Resolution
# ---------------------------------------------------------------------------

def resolve(tokens: dict[str, str], value: Value) -> str:
    """Turn a token reference into a hex string. Literals pass through."""
    if isinstance(value, tuple):
        name, alpha = value
        return f"{tokens[name]}{alpha:02X}"
    if value in tokens:
        return tokens[value]
    if value.startswith("#") or value == "opaque":
        return value
    raise KeyError(f"unknown token {value!r}")


def all_keys() -> list[tuple[str, Value]]:
    keys = list(STYLE_KEYS)
    for mode, hue in VIM_MODES:
        keys.append((f"vim.{mode}.background", (hue, A_MARK)))
        keys.append((f"vim.{mode}.foreground", "text"))
    keys += VIM_EXTRA
    for role, fg in STATUS_ROLES:
        keys.append((role, fg))
        keys.append((f"{role}.background", (fg, A_TINT)))
        keys.append((f"{role}.border", (fg, A_LINE)))
    return keys + terminal_keys()


def read_keys(path: Path) -> set[str]:
    return set(path.read_text(encoding="utf-8").split())


def build_style(tokens: dict[str, str], allowed: set[str] | None) -> dict:
    style: dict = {k: resolve(tokens, v) for k, v in all_keys() if allowed is None or k in allowed}
    style["players"] = [
        {
            "cursor": tokens[slot],
            "background": tokens[slot],
            "selection": tokens["sel"] if i == 0 else resolve(tokens, (slot, A_SELECT)),
        }
        for i, slot in enumerate(PLAYER_SLOTS)
    ]
    style["accents"] = [tokens[t] for t in ACCENT_ORDER]
    style["syntax"] = {}
    for capture, (token, font_style, font_weight) in SYNTAX.items():
        entry: dict = {"color": tokens[token]}
        if font_style:
            entry["font_style"] = font_style
        if font_weight:
            entry["font_weight"] = font_weight
        style["syntax"][capture] = entry
    return style


def build_family(strict: bool = False) -> dict:
    allowed = read_keys(KEYS_V020) if strict else None
    return {
        "$schema": SCHEMA_URL,
        "name": FAMILY,
        "author": AUTHOR,
        "themes": [
            {"name": name, "appearance": appearance, "style": build_style(TOKENS[name], allowed)}
            for name, _, appearance in VARIANTS
        ],
    }


def self_check() -> None:
    """The key map must cover the current schema exactly: nothing invented,
    nothing missing. Runs before every build so drift fails loudly."""
    names = [k for k, _ in all_keys()]
    emitted = set(names) | {"players", "accents", "syntax"}
    current = read_keys(KEYS_CURRENT)
    if emitted != current:
        raise SystemExit(f"key map drift: invented {sorted(emitted - current)} missing {sorted(current - emitted)}")
    if len(names) != len(set(names)):
        raise SystemExit(f"duplicate keys: {sorted({n for n in names if names.count(n) > 1})}")


def dumps(family: dict) -> bytes:
    return (json.dumps(family, indent=2, ensure_ascii=False) + "\n").encode()


def built_site(family: dict) -> bytes:
    """site/index.html with its two data blocks (theme JSON, spinner verbs) refilled."""
    html = SITE_PATH.read_text(encoding="utf-8")
    verbs = json.loads(VERBS_PATH.read_text(encoding="utf-8"))["spinnerVerbs"]["verbs"]
    for block, data in (("turbine-theme", family), ("turbine-verbs", verbs)):
        opening = f'<script id="{block}" type="application/json">'
        start = html.index(opening) + len(opening)
        end = html.index("</script>", start)
        blob = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
        html = html[:start] + blob + html[end:]
    return html.encode()


# Colours the installer's menu draws with.
COMMAND_TOKENS = ("bg", "surface", "elevated", "border", "text", "muted", "flame", "violet", "blue",
                  "ice", "straw", "copper", "rose", "green", "amber", "red")


def built_command() -> bytes:
    """Turbine.command with its palette block refilled."""
    lines = [f'TOKENS="{" ".join(COMMAND_TOKENS)}"', "palette() {", '  case "$1" in']
    for name, slug, _ in VARIANTS:
        pairs = " ".join(f"C_{t}={TOKENS[name][t].lstrip('#')}" for t in COMMAND_TOKENS)
        lines.append(f"    {slug.removeprefix('turbine-')}) {pairs} ;;")
    lines += ["  esac", "}"]
    source = COMMAND_PATH.read_text(encoding="utf-8")
    head, rest = source.split("Do not edit by hand.\n", 1)
    return (head + "Do not edit by hand.\n" + "\n".join(lines) + "\n# <<<\n" + rest.split("# <<<\n", 1)[1]).encode()


def zipped(name: str, data: bytes) -> bytes:
    """A zip that keeps the executable bit, which a browser download would drop.
    Stored, with a fixed date, so the bytes depend only on the contents."""
    entry = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
    entry.create_system, entry.external_attr = 3, 0o100755 << 16
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(entry, data)
    return buffer.getvalue()


def outputs() -> dict[Path, bytes]:
    """Every generated file and its exact contents."""
    family = build_family()
    built = {"themes/turbine.json": dumps(family), **ports.build_all()}
    built["ports/manifest.txt"] = ports.manifest(built)
    files = {ROOT / rel: data for rel, data in built.items()}
    if SITE_PATH.exists():
        files[SITE_PATH] = built_site(family)
    files[COMMAND_PATH] = built_command()
    files[ZIP_PATH] = zipped(COMMAND_PATH.name, files[COMMAND_PATH])
    return files


# ---------------------------------------------------------------------------
# Contrast and colour-vision report
# ---------------------------------------------------------------------------

def grade(ratio: float, floor: float) -> str:
    if floor == 3.0:
        return "pass" if ratio >= 3.0 else "FAIL"
    return "AAA" if ratio >= 7.0 else "AA" if ratio >= 4.5 else "FAIL"


# (label, fg token, bg token, floor, exempt). 4.5 = text, 3.0 = non-text (1.4.11).
PAIRS: list[tuple[str, str, str, float, bool]] = [
    ("text on bg", "text", "bg", 4.5, False),
    ("text on surface", "text", "surface", 4.5, False),
    ("text on elevated", "text", "elevated", 4.5, False),
    ("text on hover", "text", "border", 4.5, False),
    ("text on pressed", "text", "border_hi", 4.5, False),
    ("text on selection", "text", "sel", 4.5, False),
    ("muted on bg", "muted", "bg", 4.5, False),
    ("muted on surface", "muted", "surface", 4.5, False),
    ("muted on elevated", "muted", "elevated", 4.5, False),
    ("ghost on bg (comments, line numbers)", "ghost", "bg", 4.5, False),
    ("ghost on active line", "ghost", "active_ln", 4.5, False),
    ("ghost on surface (placeholders)", "ghost", "surface", 4.5, False),
    ("disabled on bg (exempt, 1.4.3)", "disabled", "bg", 4.5, True),
    ("flame on bg", "flame", "bg", 4.5, False),
    ("flame on active line", "flame", "active_ln", 4.5, False),
    ("focus ring: flame on surface (non-text)", "flame", "surface", 3.0, False),
    ("green on surface (file tree)", "green", "surface", 4.5, False),
    ("amber on surface", "amber", "surface", 4.5, False),
    ("red on surface", "red", "surface", 4.5, False),
    ("blue on surface", "blue", "surface", 4.5, False),
    ("divider: border on bg (exempt, decoration)", "border", "bg", 3.0, True),
]

# Translucent overlays that carry text: (label, overlay, host, text token, floor)
OVERLAYS: list[tuple[str, Value, str, str, float]] = [
    ("text on search match", ("blue", A_MARK), "bg", "text", 4.5),
    ("text on active search match", ("flame", A_LINE), "bg", "text", 4.5),
    ("text on document highlight (read)", ("ice", A_SOFT), "bg", "text", 4.5),
    ("text on document highlight (write)", ("straw", A_MARK), "bg", "text", 4.5),
    ("text on debugger line", ("amber", A_MARK), "bg", "text", 4.5),
    ("text on added row", ("green", A_TINT), "bg", "text", 4.5),
    ("text on deleted row", ("red", A_TINT), "bg", "text", 4.5),
    ("text on added word", ("green", A_WORD), "bg", "text", 4.5),
    ("text on deleted word", ("red", A_WORD), "bg", "text", 4.5),
    ("text on error tint", ("red", A_TINT), "surface", "text", 4.5),
    ("text on warning tint", ("amber", A_TINT), "surface", "text", 4.5),
    ("text on info tint", ("blue", A_TINT), "surface", "text", 4.5),
    ("text on vim normal pill", ("blue", A_MARK), "surface", "text", 4.5),
    ("text on vim insert pill", ("flame", A_MARK), "surface", "text", 4.5),
    ("text on vim visual pill", ("violet", A_MARK), "surface", "text", 4.5),
]

SYNTAX_HUES = ("violet", "blue", "ice", "straw", "copper", "rose", "text")
# OKLab distance x100. About 2 is just noticeable; two code colours need more.
CVD_FLOOR = {None: 7.0, "protan": 4.5, "deutan": 4.5, "tritan": 4.5}


def report() -> tuple[str, int]:
    failures = 0
    names = [n for n, _, _ in VARIANTS]
    row = lambda cells: "| " + " | ".join(cells) + " |"
    head = lambda first: [row([first, *names]), "|---" * (len(names) + 1) + "|"]

    def cell(r: float, floor: float, exempt: bool = False) -> str:
        nonlocal failures
        g = grade(r, floor)
        if g == "FAIL":
            if exempt:
                g = "below (exempt)"
            else:
                failures += 1
        return f"{r:.2f}:1 {g}"

    out = ["# Turbine contrast and colour-vision report", "",
           "Generated by `python3 build/build_theme.py --report`; PatchKiln fails if any required pair misses its "
           "floor. WCAG 2.1 relative luminance. Text needs 4.5:1, non-text UI 3:1. Translucent overlays are "
           "flattened onto their host surface first. *Exempt* rows are decoration or disabled controls.", ""]

    out += ["## Token pairs", "", *head("Pair")]
    for label, fg, bg, floor, exempt in PAIRS:
        out.append(row([label, *(cell(contrast(TOKENS[n][fg], TOKENS[n][bg]), floor, exempt) for n in names)]))

    out += ["", "## Text on translucent overlays", "", *head("Pair")]
    for label, overlay, host, fg, floor in OVERLAYS:
        out.append(row([label, *(
            cell(contrast(TOKENS[n][fg], composite(resolve(TOKENS[n], overlay), TOKENS[n][host])), floor) for n in names)]))

    out += ["", "## Syntax captures on the editor background", "", *head("Capture")]
    for capture, (token, _, _) in SYNTAX.items():
        out.append(row([f"`{capture}`", *(cell(contrast(TOKENS[n][token], TOKENS[n]["bg"]), 4.5) for n in names)]))

    out += ["", "## Terminal colours on the terminal background", "", *head("Slot")]
    for i, token in enumerate(ports.ANSI):
        if i == 0:
            continue  # ANSI black is a background slot by convention, not text.
        name = ("bright " if i > 7 else "") + ANSI_NAMES[i % 8]
        out.append(row([f"{i} {name}", *(cell(contrast(TOKENS[n][token], TOKENS[n]["bg"]), 4.5) for n in names)]))

    out += ["", "## Colour vision", "",
            "Smallest distance between any two code colours (OKLab x100), under normal vision and simulated "
            "dichromacy (Machado 2009, severity 1.0). Hues that converge are kept apart by lightness.", "",
            *head("Vision")]
    for vision, floor in CVD_FLOOR.items():
        cells = []
        for n in names:
            d, a, b = min((delta(TOKENS[n][a], TOKENS[n][b], vision), a, b)
                          for a, b in itertools.combinations(SYNTAX_HUES, 2))
            if d < floor:
                failures += 1
            cells.append(f"{d:.1f} ({a} / {b}) {'pass' if d >= floor else 'FAIL'}")
        out.append(row([f"{vision or 'typical'} (floor {floor:g})", *cells]))

    verdict = "all required pairs clear their floor" if failures == 0 else f"{failures} required pair(s) FAIL"
    return "\n".join(out + ["", f"**Result:** {verdict}.", ""]), failures


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="verify every committed output matches the generator")
    ap.add_argument("--report", action="store_true", help="write docs/contrast.md and fail on any miss")
    ap.add_argument("--strict", action="store_true", help="Zed only, limited to the pinned v0.2.0 keys (needs --out)")
    ap.add_argument("--out", type=Path, help="output path for --strict")
    args = ap.parse_args(argv)
    self_check()

    if args.report:
        text, failures = report()
        REPORT_PATH.write_text(text, encoding="utf-8")
        print(f"wrote {rel(REPORT_PATH)}: {failures} failure(s)")
        return 1 if failures else 0

    if args.strict:
        if not args.out:
            ap.error("--strict needs --out")
        args.out.write_bytes(dumps(build_family(strict=True)))
        print(f"wrote {rel(args.out)} (v0.2.0 keys only)")
        return 0

    stale = 0
    for path, data in outputs().items():
        if path.exists() and path.read_bytes() == data:
            continue
        stale += 1
        if args.check:
            print(f"out of date: {rel(path)}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            print(f"wrote {rel(path)}")
    if args.check and stale:
        print("run: python3 build/build_theme.py")
        return 1
    print(f"{len(outputs())} generated files up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
