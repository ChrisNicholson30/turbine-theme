"""Ports: the same tokens, written in each tool's own format.

Every function returns {repo-relative path: bytes}. Formats were checked against
real files, not guessed: Claude Code's documented token table (plus the two
mascot tokens read from the CLI itself), published .xccolortheme and .terminal
files, and the Zed source.
"""
from __future__ import annotations

import hashlib
import json
import plistlib

from color import composite, linear, rgb01
from tokens import AUTHOR, FAMILY, TOKENS, VARIANTS

# Terminal slots 0-15 as token names. Zed's terminal uses this list too.
ANSI = (
    "ansi_black", "red", "green", "straw", "blue", "violet", "ice", "muted_hi",
    "ghost", "red_hi", "green_hi", "straw_hi", "blue_hi", "violet_hi", "ice_hi", "text",
)
ANSI_LABELS = ("black", "red", "green", "yellow", "blue", "magenta", "cyan", "white")

REPO = "https://github.com/chrisnicholson30/turbine-theme"
VERSION = "2.0.0"


def _json(obj: object) -> bytes:
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()


# ---------------------------------------------------------------- Claude Code

def claude_theme(name: str, appearance: str) -> dict:
    """https://code.claude.com/docs/en/terminal-config (custom themes)."""
    t = TOKENS[name]
    # Claude Code paints diff and message rows as solid backgrounds, so tints
    # are flattened onto the canvas here instead of carrying alpha.
    mix = lambda token, pct, host="bg": composite(f"{t[token]}{round(pct * 2.55):02X}", t[host])
    return {
        "name": name,
        "base": appearance,
        "overrides": {
            # The mascot at the top of the welcome screen
            "clawd_body": t["flame"],
            "clawd_background": t["bg"],
            # Text and accents
            "claude": t["flame"],
            "claudeShimmer": t["flame_hi"],
            "text": t["text"],
            "inverseText": t["bg"],
            "inactive": t["muted"],
            "inactiveShimmer": t["muted_hi"],
            "subtle": t["disabled"],
            "suggestion": t["blue"],
            "permission": t["violet"],
            "permissionShimmer": t["violet_hi"],
            "remember": t["ice"],
            # Status
            "success": t["green"],
            "error": t["red"],
            "warning": t["amber"],
            "warningShimmer": t["amber_hi"],
            "merged": t["violet"],
            # Input box and modes
            "promptBorder": t["disabled"],
            "promptBorderShimmer": t["muted"],
            "planMode": t["ice"],
            "autoAccept": t["violet"],
            "bashBorder": t["rose"],
            "ide": t["blue"],
            "fastMode": t["straw"],
            "fastModeShimmer": t["straw_hi"],
            "effortUltra": t["flame"],
            # Diffs
            "diffAdded": mix("green", 18),
            "diffRemoved": mix("red", 20),
            "diffAddedDimmed": mix("green", 9),
            "diffRemovedDimmed": mix("red", 10),
            "diffAddedWord": mix("green", 36),
            "diffRemovedWord": mix("red", 40),
            # Transcript surfaces
            "userMessageBackground": t["elevated"] if appearance == "dark" else t["surface"],
            "userMessageBackgroundHover": t["border"],
            "bashMessageBackgroundColor": mix("rose", 10),
            "memoryBackgroundColor": mix("ice", 10),
            "selectionBg": t["sel"],
            "composerSidebarBackground": t["surface"],
            # Meter and speaker labels
            "rate_limit_fill": t["flame"],
            "rate_limit_empty": t["border_hi"],
            "briefLabelYou": t["ice"],
            "briefLabelClaude": t["flame"],
            # Subagents
            "red_FOR_SUBAGENTS_ONLY": t["red"],
            "orange_FOR_SUBAGENTS_ONLY": t["copper"],
            "yellow_FOR_SUBAGENTS_ONLY": t["straw"],
            "green_FOR_SUBAGENTS_ONLY": t["green"],
            "cyan_FOR_SUBAGENTS_ONLY": t["ice"],
            "blue_FOR_SUBAGENTS_ONLY": t["blue"],
            "purple_FOR_SUBAGENTS_ONLY": t["violet"],
            "pink_FOR_SUBAGENTS_ONLY": t["rose"],
            # Ultrathink sweep: the oxide sequence, hot to cool
            **{
                f"rainbow_{slot}{suffix}": t[token + hi]
                for slot, token in (
                    ("red", "red"), ("orange", "flame"), ("yellow", "straw"), ("green", "green"),
                    ("blue", "ice"), ("indigo", "blue"), ("violet", "violet"),
                )
                for suffix, hi in (("", ""), ("_shimmer", "_hi"))
            },
        },
    }


def claude_code() -> dict[str, bytes]:
    out = {f"ports/claude-code/themes/{slug}.json": _json(claude_theme(name, app)) for name, slug, app in VARIANTS}
    about = "Turbine for Claude Code: Hypersonic (OLED), Supersonic (dark) and Subsonic (light)."
    out["ports/claude-code/.claude-plugin/plugin.json"] = _json({
        "name": "turbine", "version": VERSION, "description": about,
        "author": {"name": AUTHOR}, "repository": REPO, "license": "MIT",
        "experimental": {"themes": "./themes/"},
    })
    out[".claude-plugin/marketplace.json"] = _json({
        "name": "turbine-theme", "owner": {"name": AUTHOR},
        "metadata": {"description": "The Turbine theme suite"},
        "plugins": [{"name": "turbine", "source": "./ports/claude-code", "description": about}],
    })
    return out


# ---------------------------------------------------------------------- Xcode

XCODE_SYNTAX = {
    # Cool: structure. System symbols match your own; provenance is not a colour.
    "keyword": "violet",
    "declaration.type": "ice",
    "declaration.other": "blue",
    "identifier.class": "ice", "identifier.class.system": "ice",
    "identifier.type": "ice", "identifier.type.system": "ice",
    "identifier.function": "blue", "identifier.function.system": "blue",
    # Hot: data
    "string": "straw", "character": "straw", "markup.code": "straw",
    "number": "copper", "identifier.constant": "copper", "identifier.constant.system": "copper",
    "identifier.macro": "rose", "identifier.macro.system": "rose",
    "preprocessor": "rose", "attribute": "rose",
    "regex": "rose", "regex.number": "copper", "regex.capturename": "ice", "regex.charname": "straw", "regex.other": "muted",
    # Bare metal
    "plain": "text", "identifier.variable": "text", "identifier.variable.system": "text",
    "comment": "ghost", "comment.doc": "muted", "comment.doc.keyword": "text", "mark": "text", "url": "blue",
}
XCODE_WEIGHT = {
    "comment": "RegularItalic", "comment.doc": "RegularItalic", "comment.doc.keyword": "Medium",
    "mark": "Bold", "declaration.type": "Medium", "declaration.other": "Medium",
}


def xcode() -> dict[str, bytes]:
    out = {}
    for name, _, _ in VARIANTS:
        t = TOKENS[name]
        c = lambda token, a=1.0: " ".join(f"{v:.6g}" for v in (*rgb01(t[token]), a))
        mono = lambda weight="Regular", size=13.0: f"SFMono-{weight} - {size}"
        d: dict[str, object] = {"DVTFontAndColorVersion": 1, "DVTLineSpacing": 1.15}
        for part, token in (
            ("DebuggerInput", "text"), ("DebuggerOutput", "text"), ("DebuggerPrompt", "flame"),
            ("ExectuableInput", "text"), ("ExectuableOutput", "text"),  # Apple's spelling
        ):
            d[f"DVTConsole{part}TextColor"] = c(token)
            d[f"DVTConsole{part}TextFont"] = mono("Medium" if part == "DebuggerPrompt" else "Regular")
        d |= {
            "DVTConsoleTextBackgroundColor": c("bg"),
            "DVTConsoleTextInsertionPointColor": c("flame"),
            "DVTConsoleTextSelectionColor": c("sel"),
            "DVTDebuggerInstructionPointerColor": c("amber"),
            "DVTMarkupTextBackgroundColor": c("surface"),
            "DVTMarkupTextBorderColor": c("border"),
            "DVTMarkupTextCodeFont": mono(),
            "DVTMarkupTextInlineCodeColor": c("straw"),
            "DVTMarkupTextEmphasisColor": c("text"), "DVTMarkupTextEmphasisFont": ".SFNS-RegularItalic - 13.0",
            "DVTMarkupTextStrongColor": c("text"), "DVTMarkupTextStrongFont": ".SFNS-Bold - 13.0",
            "DVTMarkupTextLinkColor": c("blue"), "DVTMarkupTextLinkFont": ".SFNS-Regular - 13.0",
            "DVTMarkupTextNormalColor": c("text"), "DVTMarkupTextNormalFont": ".SFNS-Regular - 13.0",
            "DVTMarkupTextPrimaryHeadingColor": c("text"), "DVTMarkupTextPrimaryHeadingFont": ".SFNS-Bold - 26.0",
            "DVTMarkupTextSecondaryHeadingColor": c("text"), "DVTMarkupTextSecondaryHeadingFont": ".SFNS-Bold - 20.0",
            "DVTMarkupTextOtherHeadingColor": c("muted"), "DVTMarkupTextOtherHeadingFont": ".SFNS-Bold - 16.0",
            "DVTScrollbarMarkerAnalyzerColor": c("blue"),
            "DVTScrollbarMarkerBreakpointColor": c("flame"),
            "DVTScrollbarMarkerDiffColor": c("blue"),
            "DVTScrollbarMarkerDiffConflictColor": c("amber"),
            "DVTScrollbarMarkerErrorColor": c("red"),
            "DVTScrollbarMarkerRuntimeIssueColor": c("violet"),
            "DVTScrollbarMarkerWarningColor": c("amber"),
            "DVTSourceTextBackground": c("bg"),
            "DVTSourceTextBlockDimBackgroundColor": c("surface"),
            "DVTSourceTextCurrentLineHighlightColor": c("active_ln"),
            "DVTSourceTextInsertionPointColor": c("flame"),
            "DVTSourceTextInvisiblesColor": c("disabled"),
            "DVTSourceTextSelectionColor": c("sel"),
            "DVTSourceTextSyntaxColors": {f"xcode.syntax.{k}": c(v) for k, v in sorted(XCODE_SYNTAX.items())},
            "DVTSourceTextSyntaxFonts": {f"xcode.syntax.{k}": mono(XCODE_WEIGHT.get(k, "Regular")) for k in sorted(XCODE_SYNTAX)},
        }
        out[f"ports/xcode/{name}.xccolortheme"] = plistlib.dumps(d)
    return out


# --------------------------------------------------------------- Terminal.app

# Terminal.app archives colours as "calibrated" NSColor, which is Generic RGB:
# different primaries and a 1.8 gamma. Writing sRGB numbers straight in, as many
# ports do, shifts every colour. Linear sRGB to linear Generic RGB:
_GENERIC = ((0.9749, 0.0272, -0.0019), (-0.0200, 1.0543, -0.0344), (0.0016, 0.0016, 0.9969))


def _nscolor(hex_: str) -> bytes:
    lin = linear(hex_)
    rgb = [min(max(sum(m * v for m, v in zip(row, lin)), 0.0), 1.0) ** (1 / 1.8) for row in _GENERIC]
    return plistlib.dumps({
        "$version": 100000, "$archiver": "NSKeyedArchiver", "$top": {"root": plistlib.UID(1)},
        "$objects": [
            "$null",
            {"NSRGB": (" ".join(f"{v:.6f}" for v in rgb) + "\0").encode(), "NSColorSpace": 1, "$class": plistlib.UID(2)},
            {"$classname": "NSColor", "$classes": ["NSColor", "NSObject"]},
        ],
    }, fmt=plistlib.FMT_BINARY)


def _nsfont(face: str, size: float) -> bytes:
    return plistlib.dumps({
        "$version": 100000, "$archiver": "NSKeyedArchiver", "$top": {"root": plistlib.UID(1)},
        "$objects": [
            "$null",
            {"NSSize": size, "NSfFlags": 16, "NSName": plistlib.UID(2), "$class": plistlib.UID(3)},
            face,
            {"$classname": "NSFont", "$classes": ["NSFont", "NSObject"]},
        ],
    }, fmt=plistlib.FMT_BINARY)


def apple_terminal() -> dict[str, bytes]:
    out = {}
    for name, _, _ in VARIANTS:
        t = TOKENS[name]
        d: dict[str, object] = {
            "name": name, "type": "Window Settings", "ProfileCurrentVersion": 2.07,
            "BackgroundColor": _nscolor(t["bg"]), "TextColor": _nscolor(t["text"]), "TextBoldColor": _nscolor(t["text"]),
            "CursorColor": _nscolor(t["flame"]), "SelectionColor": _nscolor(t["sel"]),
            "Font": _nsfont("SFMono-Regular", 13.0), "FontAntialias": True,
            "columnCount": 120, "rowCount": 36,
        }
        for i, token in enumerate(ANSI):
            d[f"ANSI{'Bright' if i > 7 else ''}{ANSI_LABELS[i % 8].title()}Color"] = _nscolor(t[token])
        out[f"ports/terminal/apple-terminal/{name}.terminal"] = plistlib.dumps(d)
    return out


# --------------------------------------------------- iTerm2, Ghostty and Warp

def iterm2() -> dict[str, bytes]:
    def c(hex_: str, alpha: float = 1.0) -> dict:
        r, g, b = rgb01(hex_)
        return {"Color Space": "sRGB", "Red Component": r, "Green Component": g, "Blue Component": b, "Alpha Component": alpha}
    out = {}
    for name, _, _ in VARIANTS:
        t = TOKENS[name]
        d = {f"Ansi {i} Color": c(t[token]) for i, token in enumerate(ANSI)}
        d |= {
            "Background Color": c(t["bg"]), "Foreground Color": c(t["text"]), "Bold Color": c(t["text"]),
            "Cursor Color": c(t["flame"]), "Cursor Text Color": c(t["bg"]), "Cursor Guide Color": c(t["active_ln"]),
            "Selection Color": c(t["sel"]), "Selected Text Color": c(t["text"]),
            "Link Color": c(t["blue"]), "Badge Color": c(t["flame"], 0.5),
        }
        out[f"ports/terminal/iterm2/{name}.itermcolors"] = plistlib.dumps(d)
    return out


def ghostty() -> dict[str, bytes]:
    out = {}
    for name, _, _ in VARIANTS:
        t = TOKENS[name]
        lines = [f"palette = {i}={t[token].lower()}" for i, token in enumerate(ANSI)]
        lines += [f"{k} = {t[v].lower()}" for k, v in (
            ("background", "bg"), ("foreground", "text"), ("cursor-color", "flame"), ("cursor-text", "bg"),
            ("selection-background", "sel"), ("selection-foreground", "text"),
        )]
        out[f"ports/terminal/ghostty/{name}"] = ("\n".join(lines) + "\n").encode()
    return out


def warp() -> dict[str, bytes]:
    out = {}
    for name, slug, appearance in VARIANTS:
        t = TOKENS[name]
        block = lambda toks: "".join(f"    {label}: '{t[tok].lower()}'\n" for label, tok in zip(ANSI_LABELS, toks))
        out[f"ports/terminal/warp/{slug.replace('-', '_')}.yaml"] = (
            f"name: {name}\n"
            f"accent: '{t['flame'].lower()}'\n"
            f"cursor: '{t['flame'].lower()}'\n"
            f"background: '{t['bg'].lower()}'\n"
            f"foreground: '{t['text'].lower()}'\n"
            f"details: {'darker' if appearance == 'dark' else 'lighter'}\n"
            f"terminal_colors:\n  normal:\n{block(ANSI[:8])}  bright:\n{block(ANSI[8:])}"
        ).encode()
    return out


def build_all() -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    for port in (claude_code, xcode, apple_terminal, iterm2, ghostty, warp):
        out |= port()
    return out


# Which files Turbine.command copies for each app. Order is the order it reports.
INSTALLS = (
    ("zed", "themes/"),
    ("claude", "ports/claude-code/themes/"),
    ("xcode", "ports/xcode/"),
    ("terminal", "ports/terminal/apple-terminal/"),
    ("iterm2", "ports/terminal/iterm2/"),
    ("ghostty", "ports/terminal/ghostty/"),
    ("warp", "ports/terminal/warp/"),
)


def manifest(files: dict[str, bytes]) -> bytes:
    """`sha256 app path` per line. Turbine.command uses it to skip unchanged files
    and to refuse anything that does not match."""
    lines = [
        f"{hashlib.sha256(data).hexdigest()} {app} {path}"
        for app, prefix in INSTALLS for path, data in sorted(files.items()) if path.startswith(prefix)
    ]
    return ("\n".join(lines) + "\n").encode()
