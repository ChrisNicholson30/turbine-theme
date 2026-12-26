"""Finish a 16-bit render: soft bloom from the flame only, then dither to 8 bits.

    python post.py render.png out.png [black]

`black` (0-1, default 0) is a toe: anything darker becomes true black, so OLED pixels switch off.
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom


def load16(path):
    import bpy  # the only reader here that keeps all 16 bits
    im = bpy.data.images.load(os.path.abspath(path))
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    a = np.empty(w * h * 4, "f")
    im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[::-1].copy()


def blur(plane, sigma):
    """Gaussian blur; wide ones run on a reduced copy, which is indistinguishable and far faster."""
    k = max(1, int(sigma // 6))
    if k == 1:
        return gaussian_filter(plane, sigma)
    h, w = plane.shape
    small = np.asarray(Image.fromarray(plane).reduce(k))
    small = gaussian_filter(np.pad(small, 2, mode="edge"), sigma / k)
    big = np.asarray(Image.fromarray(small).resize((small.shape[1] * k, small.shape[0] * k), Image.BICUBIC))
    return big[2 * k:2 * k + h, 2 * k:2 * k + w]


def bloom(a, amount=0.55, radii=(0.006, 0.02, 0.055), gains=(0.5, 0.5, 0.6)):
    rgb = a[..., :3]
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4).astype("f")
    hot = np.clip(lin[..., 0] - 1.35 * lin[..., 2] - 0.18, 0, None) * np.clip((lin.max(-1) - 0.35) / 0.4, 0, 1)
    mask = np.clip(hot * 3, 0, 1)
    out = np.empty_like(lin)
    for c, tint in enumerate((1, 0.55, 0.30)):
        src = lin[..., c] * mask
        glow = sum(blur(src, r * a.shape[1]) * g for r, g in zip(radii, gains)) * tint
        out[..., c] = 1 - (1 - np.clip(lin[..., c], 0, 1)) * (1 - np.clip(glow * amount * 2.2, 0, 1))
    return np.where(out <= 0.0031308, out * 12.92, 1.055 * np.clip(out, 0, 1) ** (1 / 2.4) - 0.055).astype("f")


def crush(rgb, black):
    return np.clip((rgb - black) / (1 - black), 0, 1) if black else rgb


def to8(rgb, seed=1):
    """Triangular dither hides banding in the dark gradients. True black stays untouched."""
    rng = np.random.default_rng(seed)
    noise = (rng.random(rgb.shape, "f") - rng.random(rgb.shape, "f")) / 255 * 0.5
    noise *= np.clip(rgb * 255, 0, 1)
    return (np.clip(rgb + noise, 0, 1) * 255 + 0.5).astype("uint8")


if __name__ == "__main__":
    a = load16(sys.argv[1])
    rgb = to8(crush(bloom(a), float(sys.argv[3]) if len(sys.argv) > 3 else 0))
    alpha = (a[..., 3:] * 255 + 0.5).astype("uint8")
    Image.fromarray(rgb if alpha.min() > 250 else np.concatenate([rgb, alpha], -1)).save(sys.argv[2])
