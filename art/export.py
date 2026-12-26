"""Turn finished renders into every file the repo ships.

    python art/export.py icon  TILE.png FULL.png MARKS   # finished renders; MARKS holds mark.svg
                                                         # rasterised as mark-16, -32 and -48.png
    python art/export.py walls DIR [NAME ...]        # DIR holds raw renders named after their scene
    python art/export.py site  [DIR]                 # web copies of the finished wallpapers; with DIR, the
                                                         # phone hero and link preview from the raw throat master too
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
OLED = ("throat", "iphone", "watch")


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


# scene: [(file, size, view)]. `view` is (centre x, centre y, width) in scene units for crops of the
# orthographic front-on master, which spans 7 units around the hub; None takes the frame as rendered.
SPAN = 7.0
SCENES = {
    "mac-burner": [("turbine-mac-6k-burner", (6016, 3384), None)],
    "iphone": [("turbine-iphone-17-pro-4k", (1766, 3840), None)],
    "ipad-landscape": [("turbine-ipad-11-4k-landscape", (3840, 2647), None)],
    "ipad-portrait": [("turbine-ipad-11-4k-portrait", (2647, 3840), None)],
    "throat": [("turbine-mac-6k-throat", (6016, 3384), (1.35, -0.10, 8.6))],
    "watch": [("turbine-watch-ultra-49mm", (422, 514), None), ("turbine-watch-46mm", (416, 496), None), ("turbine-watch-42mm", (374, 446), None)],
}


def sample(rgb: np.ndarray, box: tuple[float, float, float, float], size: tuple[int, int]) -> np.ndarray:
    """Resample a sub-pixel window (x0, y0, x1, y1) in float, one channel at a time."""
    return np.stack([np.asarray(Image.fromarray(rgb[..., c]).resize(size, BIG, box=box)) for c in range(3)], -1)


def fit(rgb: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """Largest centred window with the target shape."""
    (w, h), (H, W) = size, rgb.shape[:2]
    if (W, H) == size:
        return rgb
    cw, ch = min(W, H * w / h), min(H, W * h / w)
    return sample(rgb, ((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2), size)


def view(rgb: np.ndarray, size: tuple[int, int], at: tuple[float, float, float]) -> np.ndarray:
    """A window onto the master in scene units. Beyond its edge there is only unlit floor."""
    (w, h), (cx, cy, wide), n = size, at, rgb.shape[0]
    k, tall = n / SPAN, wide * h / w
    x0, y0 = (cx - wide / 2 + SPAN / 2) * k, (SPAN / 2 - cy - tall / 2) * k
    x1, y1 = x0 + wide * k, y0 + tall * k
    pad = max(0, int(np.ceil(max(-x0, -y0, x1 - n, y1 - n)))) + 8
    grown = np.pad(rgb, ((pad, pad), (pad, pad), (0, 0)))
    return sample(grown, (x0 + pad, y0 + pad, x1 + pad, y1 + pad), size)


def walls(src: str, *names: str) -> None:
    WALLS.mkdir(exist_ok=True)
    for scene in names or SCENES:
        rgb = post.crush(post.bloom(post.load16(Path(src) / f"{scene}.png")), TOE if scene in OLED else 0)
        for name, size, at in SCENES[scene]:
            out = post.to8(view(rgb, size, at) if at else fit(rgb, size))
            Image.fromarray(out).save(WALLS / f"{name}.png", optimize=True)
            print(name, out.shape[1], "x", out.shape[0], f"{(out.max(-1) == 0).mean():.0%} unlit", flush=True)


def site(src: str = "") -> None:
    def save(im: Image.Image, name: str, width: int) -> None:
        im = im.convert("RGB").resize((width, round(width * im.height / im.width)), BIG)
        im.save(SITE / f"{name}.jpg", quality=86, subsampling=0, optimize=True, progressive=True)

    for wall, name, width in (
        ("mac-6k-throat", "hero", 2752), ("mac-6k-burner", "mac-burner", 2400), ("mac-6k-throat", "mac-throat", 1200),
        ("ipad-11-4k-landscape", "ipad", 1200), ("iphone-17-pro-4k", "iphone", 720), ("watch-ultra-49mm", "watch", 422),
    ):
        save(Image.open(WALLS / f"turbine-{wall}.png"), name, width)
    if not src:
        return
    rgb = post.crush(post.bloom(post.load16(Path(src) / "throat.png")), TOE)
    save(Image.fromarray(post.to8(view(rgb, (1400, 1400), (0, 0, SPAN)))), "hero-phone", 1400)
    save(Image.fromarray(post.to8(view(rgb, (1200, 630), (1.6, 0, 9.0)))), "og", 1200)


if __name__ == "__main__":
    {"icon": icon, "walls": walls, "site": site}[sys.argv[1]](*sys.argv[2:])
