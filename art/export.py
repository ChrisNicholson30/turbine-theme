"""Turn finished renders into every file the repo ships.

    python art/export.py icon  TILE.png FULL.png MARKS   # finished renders; MARKS holds mark.svg
                                                         # rasterised as mark-16, -32 and -48.png
    python art/export.py walls DIR [NAME ...]        # DIR holds raw renders named after their scene
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

import post

ROOT = Path(__file__).resolve().parent.parent
ICON, SITE, WALLS = ROOT / "icon", ROOT / "site" / "assets", ROOT / "wallpapers"
BIG = Image.LANCZOS
TOE = 0.016   # below this an OLED pixel switches off


def mac_tile(tile: Image.Image, px: int) -> Image.Image:
    """Apple's macOS grid: an 824 px tile centred on 1024, over a soft shadow."""
    k = px / 1024
    body = tile.resize((round(824 * k),) * 2, BIG)
    at = (round(100 * k), round(100 * k))
    canvas = Image.new("RGBA", (px, px))
    shade = Image.new("L", (px, px))
    shade.paste(body.getchannel("A").point(lambda a: a * 0.42), (at[0], at[1] + round(12 * k)))
    canvas.putalpha(shade.filter(ImageFilter.GaussianBlur(14 * k)))
    canvas.alpha_composite(body, at)
    return canvas


def icon(tile_path: str, full_path: str, marks_dir: str) -> None:
    ICON.mkdir(exist_ok=True)
    tile = Image.open(tile_path).convert("RGBA")
    tile = tile.crop(tile.getbbox())
    full = Image.open(full_path).convert("RGB")
    app = mac_tile(tile, 1024)
    app.save(ICON / "turbine-1024.png", optimize=True)
    full.resize((1024, 1024), BIG).save(ICON / "turbine-1024-full-bleed.png", optimize=True)
    # Small slots use the vector mark; the rendered housing is mud below 48 px.
    marks = [Image.open(Path(marks_dir) / f"mark-{s}.png").convert("RGBA") for s in (16, 32, 48)]
    app.save(ICON / "turbine.icns", append_images=[mac_tile(tile, s) for s in (512, 256, 128)] + marks[:2])
    (ICON / "turbine-mark.svg").write_bytes((SITE / "mark.svg").read_bytes())
    tile.resize((320, 320), BIG).save(SITE / "logo-320.png", optimize=True)
    full.resize((180, 180), BIG).save(SITE / "apple-touch-icon.png", optimize=True)
    marks[1].save(SITE / "favicon-32.png", optimize=True)


# scene: (true-black toe, [(file, size or None for as rendered)])
SCENES = {
    "mac-burner": (0.0, [("turbine-mac-6k-burner", None)]),
    "mac-throat": (0.0, [("turbine-mac-6k-throat", None)]),
    "iphone": (TOE, [("turbine-iphone-17-pro-4k", None)]),
    "ipad-landscape": (TOE, [("turbine-ipad-11-4k-landscape", None)]),
    "ipad-portrait": (TOE, [("turbine-ipad-11-4k-portrait", None)]),
    "watch": (TOE, [("turbine-watch-ultra-49mm", (422, 514)), ("turbine-watch-46mm", (416, 496)), ("turbine-watch-42mm", (374, 446))]),
}


def fit(rgb: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """Centre-crop to the target shape, then resample in float."""
    (w, h), (H, W) = size, rgb.shape[:2]
    cw, ch = min(W, round(H * w / h)), min(H, round(W * h / w))
    x, y = (W - cw) // 2, (H - ch) // 2
    planes = [Image.fromarray(rgb[y:y + ch, x:x + cw, c]).resize(size, BIG) for c in range(3)]
    return np.stack([np.asarray(p) for p in planes], -1)


def walls(src: str, *names: str) -> None:
    WALLS.mkdir(exist_ok=True)
    for scene in names or SCENES:
        toe, files = SCENES[scene]
        rgb = post.crush(post.bloom(post.load16(Path(src) / f"{scene}.png")), toe)
        for name, size in files:
            out = post.to8(fit(rgb, size) if size else rgb)
            Image.fromarray(out).save(WALLS / f"{name}.png", optimize=True)
            print(name, out.shape[1], "x", out.shape[0], f"{(out.max(-1) == 0).mean():.0%} unlit")


if __name__ == "__main__":
    {"icon": icon, "walls": walls}[sys.argv[1]](*sys.argv[2:])
