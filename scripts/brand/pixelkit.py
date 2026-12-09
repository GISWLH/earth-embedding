"""Tiny pixel-art toolkit: indexed canvas, bitmap fonts, crisp SVG/PNG export."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image

# --------------------------------------------------------------------------- palette
# Every drawing uses colour *names*; a theme maps names to hex at export time, so the
# light and dark artwork are the same pixels with a different ink.
BASE = {
    # ocean ramp, dark -> light (hue shifts from indigo to cyan)
    "sea0": "#1d3b6e", "sea1": "#245a8f", "sea2": "#2f7fb3", "sea3": "#45a5cf", "sea4": "#7fcbe3",
    # land ramp, shadow -> light (hue shifts from blue-green to yellow-green)
    "land0": "#1f5a4c", "land1": "#2f7d4f", "land2": "#4d9e4c", "land3": "#82bf52", "land4": "#c2df73",
    # dry land / desert
    "sand0": "#a7774a", "sand1": "#cf9e5c", "sand2": "#ecc781",
    # ice and cloud
    "ice0": "#a9c6d9", "ice1": "#dcecf2", "ice2": "#ffffff",
    "cloud0": "#c6dbe8", "cloud1": "#f4fafc",
    # brand teal ramp
    "teal0": "#123f3f", "teal1": "#1b5e58", "teal2": "#267b72", "teal3": "#35a08f",
    "teal4": "#6fcfb7", "teal5": "#b7ecd9",
    # accents
    "orange0": "#a8502d", "orange1": "#d9733f", "orange2": "#f2a35e", "orange3": "#ffd08a",
    "berry0": "#5b3f8f", "berry1": "#7e63c4", "berry2": "#ab9bec",
    "gold0": "#b8862b", "gold1": "#e8b83f", "gold2": "#ffe08a",
    "rose1": "#e0607a", "rose2": "#f59ab0",
    "sky1": "#4f8fe0", "sky2": "#9cc4f5",
    "metal0": "#56677a", "metal1": "#8da0b3", "metal2": "#c9d6e2", "metal3": "#eef3f8",
    "panel0": "#1e3f8a", "panel1": "#2f62c4", "panel2": "#6f9bf0",
}

LIGHT = {
    **BASE,
    "ink": "#13343b",      # outlines and headline text
    "text": "#24484d",     # body text
    "muted": "#5f7a7c",    # secondary text
    "faint": "#a9bcbc",    # hairlines, dotted guides
    "hair": "#d5e2df",     # very light separators
    "card": "#ffffff",     # card fill (opaque white so cards read on any page)
    "cardtint": "#f1f8f5", # tinted card fill
    "shadow": "#d9e6e2",   # flat drop shadow under cards
    "glint": "#ffffff",
    "headline": "#13343b",
    "wm_hi": "#35a08f", "wm_mid": "#267b72", "wm_lo": "#1b5e58",
    "cardline": "#13343b",
    "spriteline": "#13343b",
    "code_fn": "#1f7a6e", "code_str": "#c8612f", "code_arg": "#24484d", "code_dim": "#8aa3a3",
    "arrow": "#35a08f",
    "maplabel": "#13343b", "maphalo": "#ffffff",
    "hatch": "#13343b", "hatchbg": "#ffffff",
}

DARK = {
    **BASE,
    "ink": "#0a1a1f",
    "text": "#d7ebe6",
    "muted": "#93b0ab",
    "faint": "#4c6866",
    "hair": "#2a3e3f",
    "card": "#14242a",
    "cardtint": "#16302f",
    "shadow": "#06171b",
    "glint": "#ffffff",
    "headline": "#e9f6f1",
    "wm_hi": "#b7ecd9", "wm_mid": "#6fcfb7", "wm_lo": "#35a08f",
    "cardline": "#3b5a5a",
    "spriteline": "#8da0b3",
    "code_fn": "#6fcfb7", "code_str": "#f2a35e", "code_arg": "#d7ebe6", "code_dim": "#6f8f8b",
    "arrow": "#6fcfb7",
    "maplabel": "#13343b", "maphalo": "#ffffff",
    "hatch": "#93b0ab", "hatchbg": "#1d2f33",
}

THEMES = {"light": LIGHT, "dark": DARK}


def hex_rgba(h: str, a: int = 255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


# --------------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w: int, h: int):
        self.w, self.h = w, h
        self.names: list[str | None] = [None]
        self.index: dict[str, int] = {}
        self.a = np.zeros((h, w), np.int16)

    # colour registry
    def c(self, name: str) -> int:
        if name not in self.index:
            self.index[name] = len(self.names)
            self.names.append(name)
        return self.index[name]

    def inside(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def put(self, x, y, name):
        x, y = int(x), int(y)
        if self.inside(x, y):
            self.a[y, x] = 0 if name is None else self.c(name)

    def get(self, x, y):
        if not self.inside(x, y):
            return None
        return self.names[self.a[y, x]]

    def rect(self, x, y, w, h, name):
        x0, y0 = max(int(x), 0), max(int(y), 0)
        x1, y1 = min(int(x + w), self.w), min(int(y + h), self.h)
        if x1 > x0 and y1 > y0:
            self.a[y0:y1, x0:x1] = 0 if name is None else self.c(name)

    def hline(self, x, y, w, name, dash=None):
        for i in range(int(w)):
            if dash is None or (i % sum(dash)) < dash[0]:
                self.put(x + i, y, name)

    def vline(self, x, y, h, name, dash=None):
        for i in range(int(h)):
            if dash is None or (i % sum(dash)) < dash[0]:
                self.put(x, y + i, name)

    def line(self, x0, y0, x1, y1, name):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.put(x0, y0, name)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def mask(self, m: np.ndarray, x: int, y: int, name):
        """Paint `name` where boolean array `m` is true, top-left at (x, y)."""
        hh, ww = m.shape
        for j in range(hh):
            yy = y + j
            if not 0 <= yy < self.h:
                continue
            for i in np.nonzero(m[j])[0]:
                self.put(x + i, yy, name)

    def sprite(self, rows: list[str], x: int, y: int, key: dict):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in key and key[ch] is not None:
                    self.put(x + i, y + j, key[ch])

    def round_rect(self, x, y, w, h, name, r=2):
        """Filled rectangle with stepped pixel corners."""
        steps = {1: [1], 2: [2, 1], 3: [3, 1, 1], 4: [4, 2, 1, 1]}[r] if r else []
        self.rect(x, y, w, h, name)
        for k, cut in enumerate(steps):
            for yy in (y + k, y + h - 1 - k):
                for i in range(cut):
                    self.put(x + i, yy, None)
                    self.put(x + w - 1 - i, yy, None)

    def round_frame(self, x, y, w, h, name, r=2):
        """1-px outline of `round_rect`."""
        tmp = Canvas(w + 2, h + 2)
        tmp.round_rect(1, 1, w, h, "x", r)
        occ = tmp.a > 0
        edge = occ & ~(
            np.roll(occ, 1, 0) & np.roll(occ, -1, 0) & np.roll(occ, 1, 1) & np.roll(occ, -1, 1)
        )
        self.mask(edge[1:-1, 1:-1], x, y, name)

    def card(self, x, y, w, h, fill="card", line="cardline", shadow="shadow", r=2, depth=2):
        """Rounded card with a flat pixel drop shadow."""
        if shadow:
            self.round_rect(x + depth, y + depth, w, h, shadow, r)
        self.round_rect(x, y, w, h, fill, r)
        if line:
            self.round_frame(x, y, w, h, line, r)

    def outline(self, name, region=None, diagonal=False, only=None):
        """Add a 1-px outline around non-empty pixels (optionally restricted)."""
        occ = self.a > 0 if only is None else np.isin(self.a, [self.c(n) for n in only])
        grow = occ.copy()
        shifts = [(0, 1), (0, -1), (1, 0), (-1, 0)]
        if diagonal:
            shifts += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
        for dy, dx in shifts:
            grow |= np.roll(np.roll(occ, dy, 0), dx, 1)
        edge = grow & (self.a == 0)
        if region is not None:
            x, y, w, h = region
            keep = np.zeros_like(edge)
            keep[max(y, 0):y + h, max(x, 0):x + w] = True
            edge &= keep
        self.a[edge] = self.c(name)

    def paste(self, other: Canvas, x: int, y: int, skip=()):
        for j in range(other.h):
            for i in range(other.w):
                v = other.a[j, i]
                if v and other.names[v] not in skip:
                    self.put(x + i, y + j, other.names[v])

    # ------------------------------------------------------------------ export
    def to_rgba(self, theme: dict, overrides: dict | None = None) -> np.ndarray:
        pal = dict(theme)
        if overrides:
            pal.update(overrides)
        lut = np.zeros((len(self.names), 4), np.uint8)
        for i, n in enumerate(self.names):
            if n is not None:
                lut[i] = hex_rgba(pal[n])
        return lut[self.a]

    def save_png(self, path, theme, scale=4, overrides=None):
        rgba = self.to_rgba(theme, overrides)
        img = Image.fromarray(rgba, "RGBA").resize((self.w * scale, self.h * scale), Image.NEAREST)
        img.save(path, optimize=True)
        return img

    def svg(self, theme, scale=4, overrides=None, title=None) -> str:
        pal = dict(theme)
        if overrides:
            pal.update(overrides)
        parts = []
        for idx, name in enumerate(self.names):
            if name is None:
                continue
            m = self.a == idx
            if not m.any():
                continue
            parts.append((pal[name], _rects_path(m)))
        # merge identical colours (several names can map to one hex)
        merged: dict[str, list[str]] = {}
        for col, d in parts:
            merged.setdefault(col, []).append(d)
        body = "".join(f'<path fill="{col}" d="{"".join(ds)}"/>' for col, ds in merged.items())
        t = f"<title>{title}</title>" if title else ""
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w * scale}" height="{self.h * scale}" shape-rendering="crispEdges">'
            f"{t}{body}</svg>"
        )

    def save_svg(self, path, theme, scale=4, overrides=None, title=None):
        Path(path).write_text(self.svg(theme, scale, overrides, title), encoding="utf-8")


def _rects_path(m: np.ndarray) -> str:
    """Greedy rectangle cover of a boolean mask -> compact SVG path data."""
    h, w = m.shape
    used = np.zeros_like(m)
    out = []
    for y in range(h):
        row = m[y] & ~used[y]
        x = 0
        while x < w:
            if not row[x]:
                x += 1
                continue
            x1 = x
            while x1 < w and row[x1]:
                x1 += 1
            # extend downwards while the same span is fully free
            y1 = y + 1
            while y1 < h and m[y1, x:x1].all() and not used[y1, x:x1].any():
                y1 += 1
            used[y:y1, x:x1] = True
            out.append(f"M{x} {y}h{x1 - x}v{y1 - y}h{x - x1}z")
            x = x1
    return "".join(out)


# --------------------------------------------------------------------------- small font
# 5x7 proportional pixel font. Row 0 = cap top, row 6 = baseline row, rows 7-8 descend.
_SMALL = r"""
A
.###.
#...#
#...#
#####
#...#
#...#
#...#
B
####.
#...#
#...#
####.
#...#
#...#
####.
C
.###.
#...#
#....
#....
#....
#...#
.###.
D
####.
#...#
#...#
#...#
#...#
#...#
####.
E
#####
#....
#....
####.
#....
#....
#####
F
#####
#....
#....
####.
#....
#....
#....
G
.###.
#...#
#....
#.###
#...#
#...#
.####
H
#...#
#...#
#...#
#####
#...#
#...#
#...#
I
###
.#.
.#.
.#.
.#.
.#.
###
J
....#
....#
....#
....#
#...#
#...#
.###.
K
#...#
#..#.
#.#..
##...
#.#..
#..#.
#...#
L
#....
#....
#....
#....
#....
#....
#####
M
#...#
##.##
#.#.#
#.#.#
#...#
#...#
#...#
N
#...#
#...#
##..#
#.#.#
#..##
#...#
#...#
O
.###.
#...#
#...#
#...#
#...#
#...#
.###.
P
####.
#...#
#...#
####.
#....
#....
#....
Q
.###.
#...#
#...#
#...#
#.#.#
#..#.
.##.#
R
####.
#...#
#...#
####.
#.#..
#..#.
#...#
S
.####
#....
#....
.###.
....#
....#
####.
T
#####
..#..
..#..
..#..
..#..
..#..
..#..
U
#...#
#...#
#...#
#...#
#...#
#...#
.###.
V
#...#
#...#
#...#
#...#
#...#
.#.#.
..#..
W
#...#
#...#
#...#
#.#.#
#.#.#
#.#.#
.#.#.
X
#...#
#...#
.#.#.
..#..
.#.#.
#...#
#...#
Y
#...#
#...#
.#.#.
..#..
..#..
..#..
..#..
Z
#####
....#
...#.
..#..
.#...
#....
#####
a
....
....
.##.
...#
.###
#..#
.###
b
#...
#...
###.
#..#
#..#
#..#
###.
c
....
....
.###
#...
#...
#...
.###
d
...#
...#
.###
#..#
#..#
#..#
.###
e
....
....
.##.
#..#
####
#...
.###
f
.##
#..
###
#..
#..
#..
#..
g
....
....
.###
#..#
#..#
#..#
.###
...#
.##.
h
#...
#...
###.
#..#
#..#
#..#
#..#
i
#
.
#
#
#
#
#
j
.#
..
.#
.#
.#
.#
.#
.#
#.
k
#...
#...
#..#
#.#.
##..
#.#.
#..#
l
#.
#.
#.
#.
#.
#.
.#
m
.....
.....
####.
#.#.#
#.#.#
#.#.#
#.#.#
n
....
....
###.
#..#
#..#
#..#
#..#
o
....
....
.##.
#..#
#..#
#..#
.##.
p
....
....
###.
#..#
#..#
#..#
###.
#...
#...
q
....
....
.###
#..#
#..#
#..#
.###
...#
...#
r
....
....
#.##
##..
#...
#...
#...
s
....
....
.###
#...
.##.
...#
###.
t
.#.
.#.
###
.#.
.#.
.#.
..#
u
....
....
#..#
#..#
#..#
#..#
.###
v
.....
.....
#...#
#...#
.#.#.
.#.#.
..#..
w
.....
.....
#...#
#...#
#.#.#
#.#.#
.#.#.
x
....
....
#..#
#..#
.##.
#..#
#..#
y
....
....
#..#
#..#
#..#
#..#
.###
...#
.##.
z
....
....
####
...#
.##.
#...
####
0
.##.
#..#
#..#
#..#
#..#
#..#
.##.
1
.#.
##.
.#.
.#.
.#.
.#.
###
2
.##.
#..#
...#
..#.
.#..
#...
####
3
###.
...#
...#
.##.
...#
...#
###.
4
#..#
#..#
#..#
####
...#
...#
...#
5
####
#...
#...
###.
...#
...#
###.
6
.##.
#...
#...
###.
#..#
#..#
.##.
7
####
...#
...#
..#.
.#..
.#..
.#..
8
.##.
#..#
#..#
.##.
#..#
#..#
.##.
9
.##.
#..#
#..#
.###
...#
...#
.##.
.
.
.
.
.
.
.
#
,
.
.
.
.
.
.
#
#
:
.
.
.
#
.
.
#
;
.
.
.
#
.
.
#
#
-
...
...
...
...
###
...
...
_
....
....
....
....
....
....
....
####
(
.#
#.
#.
#.
#.
#.
.#
)
#.
.#
.#
.#
.#
.#
#.
[
##
#.
#.
#.
#.
#.
##
]
##
.#
.#
.#
.#
.#
##
/
..#
..#
.#.
.#.
.#.
#..
#..
'
#
#
"
#.#
#.#
=
....
....
....
####
....
####
....
+
...
...
...
.#.
###
.#.
...
>
...
...
#..
.#.
..#
.#.
#..
<
...
...
..#
.#.
#..
.#.
..#
!
#
#
#
#
#
.
#
?
.##.
#..#
...#
..#.
.#..
....
.#..
|
#
#
#
#
#
#
#
#
*
...
...
#.#
.#.
#.#
...
...
%
##..#
##.#.
...#.
..#..
.#...
.#.##
#..##
°
.#.
#.#
.#.
→
......
......
...#..
....#.
######
....#.
...#..
←
.....
.....
..#..
.#...
#####
.#...
..#..
·
.
.
.
.
#
.
.
×
...
...
...
#.#
.#.
#.#
...
≈
....
....
.#.#
#.#.
....
.#.#
#.#.
–
....
....
....
....
####
....
....
↓
..#..
..#..
..#..
..#..
#.#.#
.###.
..#..
≠
....
....
...#
####
..#.
####
.#..
@
.###.
#...#
#.###
#.#.#
#.##.
#....
.###.
&
.##..
#..#.
.##..
.#...
#.#.#
#..#.
.##.#
#
.#.#.
#####
.#.#.
.#.#.
.#.#.
#####
.#.#.
"""


def _parse_font(src: str) -> dict[str, list[str]]:
    glyphs: dict[str, list[str]] = {}
    lines = [ln for ln in src.strip("\n").split("\n")]
    i = 0
    while i < len(lines):
        ch = lines[i]
        i += 1
        rows = []
        while i < len(lines) and set(lines[i]) <= {".", "#"} and lines[i] != "":
            # a single "." or "#" line could also be a glyph name; glyph names never
            # follow a full glyph, so detect by width consistency
            if rows and len(lines[i]) != len(rows[0]):
                break
            rows.append(lines[i])
            i += 1
        glyphs[ch] = rows
    return glyphs


SMALL = _parse_font(_SMALL)
SMALL[" "] = ["..."]


def _bolden(g: list[str]) -> list[str]:
    out = []
    for row in g:
        r = list(row + ".")
        for k, ch in enumerate(row):
            if ch == "#":
                r[k + 1] = "#"
        out.append("".join(r))
    return out


SMALL_BOLD = {k: (_bolden(v) if k != " " else ["...."]) for k, v in SMALL.items()}
SMALL_BOLD.update({
    "m": [".......", ".......", "#######.", "##.##.##", "##.##.##", "##.##.##", "##.##.##"],
    "w": ["......", ".......", "##...##", "##...##", "##.#.##", "##.#.##", ".##.##."],
    "M": ["##...##", "###.###", "##.#.##", "##.#.##", "##...##", "##...##", "##...##"],
    "N": ["##...##", "###..##", "####.##", "##.####", "##..###", "##...##", "##...##"],
    "W": ["##...##", "##...##", "##...##", "##.#.##", "##.#.##", "##.#.##", ".##.##."],
    "→": ["......", "......", "...#..", "....#.", "######", "....#.", "...#.."],
})
for _k in ("m", "w"):
    _w = max(len(r) for r in SMALL_BOLD[_k])
    SMALL_BOLD[_k] = [r.ljust(_w, ".") for r in SMALL_BOLD[_k]]


def text_width(s: str, font=SMALL, spacing=1) -> int:
    w = 0
    for k, ch in enumerate(s):
        g = font.get(ch, font["?"])
        w += len(g[0]) + (spacing if k < len(s) - 1 else 0)
    return w


def draw_text(cv: Canvas, s: str, x: int, y: int, name: str, font=SMALL, spacing=1, shadow=None):
    """Draw text with its cap-top at y. Returns the advance width."""
    cx = x
    for ch in s:
        g = font.get(ch, font["?"])
        for j, row in enumerate(g):
            for i, p in enumerate(row):
                if p == "#":
                    if shadow:
                        cv.put(cx + i + shadow[1], y + j + shadow[2], shadow[0])
                    cv.put(cx + i, y + j, name)
        cx += len(g[0]) + spacing
    return cx - x - spacing


# --------------------------------------------------------------------------- display font
def _sample(w, h, f):
    yy, xx = np.mgrid[0:h, 0:w]
    return f(xx + 0.5, yy + 0.5)


def _ring(x, y, cx, cy, rx, ry, t):
    o = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0
    i = ((x - cx) / (rx - t)) ** 2 + ((y - cy) / (ry - t)) ** 2 <= 1.0
    return o & ~i


def build_display(xh=14, s=3, asc=6, desc=6):
    """Geometric bold lowercase rasterised on the pixel grid (Futura-like)."""
    H = asc + xh + desc
    top = asc                 # first x-height row
    base = asc + xh           # baseline (exclusive bottom of x-height)
    cy = top + xh / 2
    R = xh / 2
    W = xh                    # bowl width
    G: dict[str, np.ndarray] = {}

    def bowl(x, y, cx=W / 2, rx=R):
        return _ring(x, y, cx, cy, rx + 0.15, R + 0.15, s)

    def rect(x, y, x0, x1, y0, y1):
        return (x >= x0) & (x < x1) & (y >= y0) & (y < y1)

    G["o"] = _sample(W, H, lambda x, y: bowl(x, y))
    G["a"] = _sample(W, H, lambda x, y: bowl(x, y) | rect(x, y, W - s, W, top, base))
    G["d"] = _sample(W, H, lambda x, y: bowl(x, y) | rect(x, y, W - s, W, 0, base))
    G["b"] = _sample(W, H, lambda x, y: bowl(x, y) | rect(x, y, 0, s, 0, base))

    G["g"] = _sample(W, H, lambda x, y: bowl(x, y) | rect(x, y, W - s, W, top, base + 1))
    tail = [  # hand-placed descender, scaled from the 14-px design
        "...........###",
        "..###.....####",
        "..###########.",
        "...#########..",
        ".....#####....",
    ]
    for j, row in enumerate(tail):
        if base + j < H:
            G["g"][base + j, :] |= np.array([ch == "#" for ch in row.rjust(W, ".")[-W:]])

    def e_shape(x, y):
        b = bowl(x, y)
        bar = rect(x, y, 0, W, math.floor(cy - s / 2), math.floor(cy - s / 2) + s)
        bar_bottom = math.floor(cy - s / 2) + s
        cut = (x > W / 2 + 1.5) & (y > bar_bottom) & (y < base - s)
        return (b | bar & (((x - W / 2) / R) ** 2 + ((y - cy) / R) ** 2 <= 1.02)) & ~cut

    G["e"] = _sample(W, H, e_shape)

    def n_shape(x, y, stem_top):
        arch = _ring(x, y, W / 2, cy, R + 0.15, R + 0.15, s) & (y < cy)
        return arch | rect(x, y, 0, s, stem_top, base) | rect(x, y, W - s, W, cy, base)

    G["n"] = _sample(W, H, lambda x, y: n_shape(x, y, top))
    G["h"] = _sample(W, H, lambda x, y: n_shape(x, y, 0))
    rw = W - 3

    def r_shape(x, y):
        arch = _ring(x, y, W / 2, cy, R + 0.15, R + 0.15, s) & (y < cy - 2.5) & (x < rw)
        return arch | rect(x, y, 0, s, top, base)

    G["r"] = _sample(rw, H, r_shape)
    mw = 2 * W - s

    def m_shape(x, y):
        a1 = _ring(x, y, W / 2, cy, R + 0.15, R + 0.15, s) & (y < cy)
        a2 = _ring(x, y, W - s + W / 2, cy, R + 0.15, R + 0.15, s) & (y < cy)
        return a1 | a2 | rect(x, y, 0, s, top, base) | rect(x, y, W - s, W, cy, base) | rect(x, y, mw - s, mw, cy, base)

    G["m"] = _sample(mw, H, m_shape)
    tw = s + 6

    def t_shape(x, y):
        stem = rect(x, y, 2, 2 + s, asc - 3, base - 2)
        foot = _ring(x, y, 2 + s + 2.5, base - 4, 5.2, 4.2, s) & (y > base - 4) & (x < tw) & (x > 1.5)
        bar = rect(x, y, 0, tw, top, top + s)
        return stem | bar | foot

    G["t"] = _sample(tw, H, t_shape)
    G["i"] = _sample(s, H, lambda x, y: rect(x, y, 0, s, top, base) | rect(x, y, 0, s, asc - s - 2, asc - 2))
    G["-"] = _sample(7, H, lambda x, y: rect(x, y, 0, 7, math.floor(cy - s / 2), math.floor(cy - s / 2) + s))
    G[" "] = np.zeros((H, 6), bool)
    return G, {"H": H, "top": top, "base": base}


def display_layout(word, glyphs, spacing=3, kern=None):
    kern = kern or {}
    xs, x = [], 0
    for k, ch in enumerate(word):
        if k:
            x += spacing + kern.get(word[k - 1] + ch, 0)
        xs.append(x)
        x += glyphs[ch].shape[1]
    return xs, x
