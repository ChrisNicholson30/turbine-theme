"""Turbine tokens: the single source of colour for every port.

The idea: heat-tinted titanium. When titanium is heated it grows a clear oxide
film, and the film's thickness in nanometres sets the colour you see: straw,
copper, rose, violet, blue, ice. Turbine takes its hues from that sequence
and gives them one rule:

    Structure runs cool. Data runs hot. One flame marks where you are.

    cool   violet keywords · blue functions · ice types
    hot    straw strings · copper numbers and constants · rose escapes, macros
    flame  caret, focus, active line, current match, and nothing else

Green, amber and red are never used for syntax, so in an editor they always
mean git or diagnostics.

Every value is OKLCH (lightness 0-1, chroma, hue in degrees). Lightness is
chosen for contrast, hue for meaning, chroma for calm. `build/color.py` maps
to sRGB by reducing chroma only.
"""
from __future__ import annotations

from color import oklch

LCH = tuple[float, float, float]

FAMILY = "Turbine"
AUTHOR = "Christopher Nicholson"

# Picker order. (name, slug, appearance)
VARIANTS = [
    ("Turbine Hypersonic", "turbine-hypersonic", "dark"),
    ("Turbine Supersonic", "turbine-supersonic", "dark"),
    ("Turbine Subsonic", "turbine-subsonic", "light"),
]

# Oxide film thickness (nm) at which titanium shows each hue. Computed with
# art/oxide.py (Airy reflectance of TiO2 on Ti under D65, CIE 1931).
OXIDE_NM = {"straw": 119, "copper": 130, "rose": 137, "violet": 157, "blue": 50, "ice": 74}

_DARK_SIGNAL: dict[str, LCH] = {
    "flame":  (0.735, 0.175, 46),
    "violet": (0.705, 0.155, 299),
    "blue":   (0.785, 0.115, 248),
    "ice":    (0.870, 0.078, 220),
    "straw":  (0.875, 0.105, 94),
    "copper": (0.790, 0.115, 55),
    "rose":   (0.720, 0.130, 2),
    "green":  (0.790, 0.130, 155),
    "amber":  (0.830, 0.150, 78),
    "red":    (0.680, 0.195, 25),
}

SPEC: dict[str, dict[str, LCH]] = {
    # OLED. The canvas is unlit. Text is held a little lower than on Supersonic
    # because full-contrast type on true black smears for many readers.
    "Turbine Hypersonic": {
        "bg":        (0.000, 0.000, 280),
        "surface":   (0.170, 0.005, 280),
        "elevated":  (0.210, 0.006, 280),
        "border":    (0.262, 0.007, 280),
        "border_hi": (0.365, 0.010, 280),
        "text":      (0.890, 0.008, 80),
        "muted":     (0.665, 0.012, 280),
        "ghost":     (0.600, 0.012, 280),
        "disabled":  (0.480, 0.012, 280),
        "sel":       (0.300, 0.060, 282),
        "active_ln": (0.160, 0.006, 280),
        **_DARK_SIGNAL,
    },
    # Desk default. Graphite, not navy: just enough violet to sit with the oxide.
    "Turbine Supersonic": {
        "bg":        (0.205, 0.006, 280),
        "surface":   (0.236, 0.007, 280),
        "elevated":  (0.272, 0.008, 280),
        "border":    (0.308, 0.009, 280),
        "border_hi": (0.400, 0.012, 280),
        "text":      (0.910, 0.008, 80),
        "muted":     (0.690, 0.013, 280),
        "ghost":     (0.632, 0.013, 280),
        "disabled":  (0.510, 0.013, 280),
        "sel":       (0.345, 0.062, 282),
        "active_ln": (0.236, 0.007, 280),
        **_DARK_SIGNAL,
    },
    # Daylight. Thermal-barrier ceramic: a cool white, never cream.
    "Turbine Subsonic": {
        "bg":        (0.978, 0.002, 280),
        "surface":   (0.950, 0.004, 280),
        "elevated":  (1.000, 0.000, 280),
        "border":    (0.898, 0.006, 280),
        "border_hi": (0.810, 0.010, 280),
        "text":      (0.265, 0.014, 280),
        "muted":     (0.480, 0.016, 280),
        "ghost":     (0.520, 0.016, 280),
        "disabled":  (0.670, 0.014, 280),
        "sel":       (0.890, 0.042, 282),
        "active_ln": (0.955, 0.004, 280),
        "flame":     (0.550, 0.190, 41),
        "violet":    (0.410, 0.195, 294),
        "blue":      (0.530, 0.160, 252),
        "ice":       (0.440, 0.080, 211),
        "straw":     (0.543, 0.112, 86),
        "copper":    (0.405, 0.115, 48),
        "rose":      (0.480, 0.185, 6),
        "green":     (0.490, 0.120, 155),
        "amber":     (0.525, 0.115, 70),
        "red":       (0.520, 0.205, 27),
    },
}

SIGNAL = ("flame", "violet", "blue", "ice", "straw", "copper", "rose", "green", "amber", "red")

# `x_hi` is x one step away from the canvas: ANSI bright colours, shimmers.
_STEP = {"dark": (+0.065, 0.85), "light": (-0.065, 0.95)}


def build_tokens() -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    for name, _, appearance in VARIANTS:
        spec = SPEC[name]
        dl, kc = _STEP[appearance]
        tokens = {k: oklch(*v) for k, v in spec.items()}
        for k in (*SIGNAL, "muted"):
            L, C, h = spec[k]
            tokens[f"{k}_hi"] = oklch(min(L + dl, 1.0), C * kc, h)
        # ANSI 0 is a fill on dark canvases and ink on light ones.
        tokens["ansi_black"] = tokens["elevated" if appearance == "dark" else "text"]
        out[name] = tokens
    return out


TOKENS = build_tokens()
