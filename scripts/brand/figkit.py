"""Pixel-chrome figures with embedded data rasters."""
from __future__ import annotations

import numpy as np
from PIL import Image
from pixelkit import SMALL, Canvas, draw_text


def srgb_gamma(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def oklab_to_srgb(L, a, b):
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    bb = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return srgb_gamma(np.stack([r, g, bb], -1))


HUE_TURN = 240.0  # one fixed rotation for every panel, chosen once for legibility


def pca_display(rgb01, lo=0.40, hi=0.90, chroma=0.13, turn=HUE_TURN):
    """Three stretched PCs -> OKLab: PC1 lightness, PC2/PC3 the two opponent hues."""
    rgb01 = np.asarray(rgb01, float)
    L = lo + (hi - lo) * rgb01[..., 0]
    a0 = (rgb01[..., 1] - 0.5) * 2 * chroma
    b0 = (rgb01[..., 2] - 0.5) * 2 * chroma
    t = np.radians(turn)
    a = a0 * np.cos(t) - b0 * np.sin(t)
    b = a0 * np.sin(t) + b0 * np.cos(t)
    return oklab_to_srgb(L, a, b)


def to_u8(rgb):
    return (np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)


class Figure:
    def __init__(self, w, h, scale=4):
        self.w, self.h, self.s = w, h, scale
        self.cv = Canvas(w, h)        # under the rasters
        self.top = Canvas(w, h)       # over the rasters
        self.rasters = []             # (x, y, w, h, rgb_u8, r)

    def set_height(self, h):
        """Trim or pad both pixel layers to a final height."""
        for cv in (self.cv, self.top):
            a = np.zeros((h, cv.w), cv.a.dtype)
            n = min(h, cv.h)
            a[:n] = cv.a[:n]
            cv.a, cv.h = a, h
        self.h = h

    def fit(self, gh, gw, bw, bh):
        """Largest integer logical box with the data aspect inside (bw, bh)."""
        k = min(bw / gw, bh / gh)
        return max(1, round(gw * k)), max(1, round(gh * k))

    def raster(self, rgb_u8, x, y, w, h, r=2, shadow="shadow", frame=None, smooth=False):
        if shadow:
            self.cv.round_rect(x + 1, y + 1, w, h, shadow, r)
        if frame:
            self.cv.round_rect(x - 1, y - 1, w + 2, h + 2, frame, r + 1 if r else 0)
        self.rasters.append((x, y, w, h, rgb_u8, r, smooth))

    def render(self, theme) -> Image.Image:
        s = self.s
        base = Image.fromarray(self.cv.to_rgba(theme), "RGBA").resize((self.w * s, self.h * s), Image.NEAREST)
        for x, y, w, h, rgb, r, smooth in self.rasters:
            src = Image.fromarray(rgb, "RGB")
            size = (w * s, h * s)
            if size[0] >= src.width and size[1] >= src.height and not smooth:
                im = src.resize(size, Image.NEAREST)
            else:
                im = src.resize(size, Image.BOX if not smooth else Image.LANCZOS)
            mask = Canvas(w, h)
            mask.round_rect(0, 0, w, h, "x", r)
            m = Image.fromarray(((mask.a > 0) * 255).astype(np.uint8), "L").resize(size, Image.NEAREST)
            base.paste(im, (x * s, y * s), m)
        over = Image.fromarray(self.top.to_rgba(theme), "RGBA").resize((self.w * s, self.h * s), Image.NEAREST)
        base.alpha_composite(over)
        return base


def halo_text(cv, s, x, y, col="maplabel", halo="maphalo", font=SMALL):
    """Text with a 1-px halo so it reads on top of imagery."""
    tmp = Canvas(cv.w, cv.h)
    draw_text(tmp, s, x, y, "t", font=font)
    occ = tmp.a > 0
    grow = occ.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            grow |= np.roll(np.roll(occ, dy, 0), dx, 1)
    cv.a[grow & ~occ] = cv.c(halo)
    draw_text(cv, s, x, y, col, font=font)


def save_variants(fig: Figure, stem, themes, fmt="webp"):
    out = {}
    for name, theme in themes.items():
        im = fig.render(theme)
        path = f"{stem}-{name}.{fmt}" if name != "light" else f"{stem}.{fmt}"
        if fmt == "webp":
            im.save(path, lossless=True, quality=100, method=6)
        else:
            im.save(path, optimize=True)
        out[name] = path
    return out
