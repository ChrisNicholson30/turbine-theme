"""Colour maths for Turbine. Standard library only.

OKLCH to sRGB with chroma-only gamut mapping, WCAG contrast, alpha compositing
and colour-vision simulation. Everything downstream imports from here, so the
generator, the contrast report and every port agree to the last digit.
"""
from __future__ import annotations

import math

RGB = tuple[float, float, float]


# --------------------------------------------------------------- conversions

def _to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _to_gamma(c: float) -> float:
    c = min(max(c, 0.0), 1.0)
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def _oklab_to_linear(L: float, a: float, b: float) -> RGB:
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    )


def _linear_to_oklab(rgb: RGB) -> RGB:
    r, g, b = rgb
    l = math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return (
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    )


def _in_gamut(rgb: RGB) -> bool:
    return all(-1e-4 <= c <= 1 + 1e-4 for c in rgb)


def oklch(L: float, C: float, h: float) -> str:
    """OKLCH to #RRGGBB. Out-of-gamut colours lose chroma, never hue or lightness."""
    ca, sa = math.cos(math.radians(h)), math.sin(math.radians(h))
    if not _in_gamut(_oklab_to_linear(L, C * ca, C * sa)):
        lo, hi = 0.0, C
        for _ in range(28):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if _in_gamut(_oklab_to_linear(L, mid * ca, mid * sa)) else (lo, mid)
        C = lo
    return "#%02X%02X%02X" % tuple(round(_to_gamma(c) * 255) for c in _oklab_to_linear(L, C * ca, C * sa))


def rgb01(hex_: str) -> RGB:
    h = hex_.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def linear(hex_: str) -> RGB:
    return tuple(_to_linear(c) for c in rgb01(hex_))  # type: ignore[return-value]


# ------------------------------------------------------------------ contrast

def luminance(hex_: str) -> float:
    r, g, b = linear(hex_)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    """WCAG 2.1 contrast ratio. Alpha digits, if present, are ignored."""
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def composite(fg_hex8: str, bg_hex6: str) -> str:
    """Flatten #RRGGBBAA onto an opaque background, the way the GPU will."""
    t = int(fg_hex8.lstrip("#")[6:8] or "FF", 16) / 255
    return "#%02X%02X%02X" % tuple(
        round((f * t + b * (1 - t)) * 255) for f, b in zip(rgb01(fg_hex8), rgb01(bg_hex6))
    )


# --------------------------------------------------- colour-vision deficiency

# Machado, Oliveira & Fernandes (2009), severity 1.0, applied in linear RGB.
CVD = {
    "protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "tritan": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900)),
}


def delta(a: str, b: str, vision: str | None = None) -> float:
    """Perceptual distance in OKLab, times 100. About 2 is just noticeable."""
    pts = []
    for hex_ in (a, b):
        c = linear(hex_)
        if vision:
            c = tuple(min(max(sum(k * v for k, v in zip(row, c)), 0.0), 1.0) for row in CVD[vision])
        pts.append(_linear_to_oklab(c))  # type: ignore[arg-type]
    return 100 * math.dist(*pts)
