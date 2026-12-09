"""Scenes for the logo, the README banner and the two diagrams.

Every scene is drawn on a logical pixel grid and returned as a `Canvas`; the caller
exports it with a light or dark theme. Desktop scenes share a 466-px page width so the
README can show every pixel at the same size.
"""
from __future__ import annotations

import math

import numpy as np
from globe import ICE, LAND, SAND, SEA, render_globe
from pixelkit import SMALL_BOLD, Canvas, build_display, display_layout, draw_text, text_width
from sprites import (
    ARROW_HEAD_D,
    ARROW_HEAD_R,
    ICON_CHART,
    ICON_CHART_KEY,
    ICON_GRIDCELLS,
    ICON_GRIDCELLS_KEY,
    ICON_IMAGE,
    ICON_IMAGE_KEY,
    ICON_LEARN,
    ICON_LEARN_KEY,
    ICON_LINEAR,
    ICON_LINEAR_KEY,
    ICON_MAP,
    ICON_MAP_KEY,
    ICON_PIN,
    ICON_PIN_KEY,
    ICON_REGION,
    ICON_REGION_KEY,
    ICON_SEARCH,
    ICON_SEARCH_KEY,
    ICON_SPLIT,
    ICON_SPLIT_KEY,
    ICON_STACK,
    ICON_STACK_KEY,
    ICON_TABLE,
    ICON_TABLE_KEY,
    SATELLITE_BIG,
    SATELLITE_KEY,
    SPARK,
    SPARK_SMALL,
)

PAGE = 466
BRAND_CELLS = ["teal3", "orange1", "berry2", "gold1", "teal4", "teal2"]
ICONS = {
    "image": (ICON_IMAGE, ICON_IMAGE_KEY), "pin": (ICON_PIN, ICON_PIN_KEY),
    "stack": (ICON_STACK, ICON_STACK_KEY), "map": (ICON_MAP, ICON_MAP_KEY),
    "search": (ICON_SEARCH, ICON_SEARCH_KEY), "learn": (ICON_LEARN, ICON_LEARN_KEY),
    "cells": (ICON_GRIDCELLS, ICON_GRIDCELLS_KEY), "table": (ICON_TABLE, ICON_TABLE_KEY),
    "split": (ICON_SPLIT, ICON_SPLIT_KEY), "linear": (ICON_LINEAR, ICON_LINEAR_KEY),
    "chart": (ICON_CHART, ICON_CHART_KEY), "region": (ICON_REGION, ICON_REGION_KEY),
}


def brighter(name, k=1):
    for ramp in (SEA, LAND, SAND, ICE):
        if name in ramp:
            return ramp[min(ramp.index(name) + k, len(ramp) - 1)]
    return name


def icon(cv, name, x, y):
    rows, key = ICONS[name]
    cv.sprite(rows, x, y, {k: ("spriteline" if v == "ink" else v) for k, v in key.items()})


# --------------------------------------------------------------------------- logo
def logo(size=32, r=11, lon0=22, lat0=20,
         escape=((25, 25, "orange1"), (28, 22, "teal3"), (22, 28, "berry2"))):
    """Globe in vector brackets; its lower-right quarter is quantised into 2x2 cells."""
    cv = Canvas(size, size)
    g, disk = render_globe(r, lon0=lon0, lat0=lat0, clouds=0, dither=0.0, rim=True,
                           outline=None, disk_r=r - 0.2)
    o, c = size // 2 - r - 1, size // 2
    full = np.zeros((size, size), bool)
    full[o:o + g.h, o:o + g.w] = disk
    quarter = np.zeros_like(full)
    quarter[c:, c:] = True
    for y, x in zip(*np.nonzero(full & ~quarter), strict=False):
        cv.put(x, y, g.get(x - o, y - o))
    ring = Canvas(size, size)
    ring.mask(full, 0, 0, "x")
    ring.outline("ink")
    for y, x in zip(*np.nonzero(ring.a == ring.c("ink")), strict=False):
        if not (x >= c and y >= c):  # outline the silhouette, never the encoded quarter
            cv.put(x, y, "ink")
    for cy in range(c, size, 3):
        for cx in range(c, size, 3):
            if full[cy:cy + 2, cx:cx + 2].sum() >= 3:
                cv.rect(cx, cy, 2, 2, brighter(g.get(cx - o, cy - o), 1))
    for x, y, col in escape:
        cv.rect(x, y, 2, 2, col)
    for x0, sx in ((0, 0), (size - 2, size - 4)):
        cv.rect(x0, 1, 2, size - 2, "headline")
        cv.rect(sx, 1, 4, 2, "headline")
        cv.rect(sx, size - 3, 4, 2, "headline")
    return cv


# --------------------------------------------------------------------------- banner
def encoded_globe(cv, cx, cy, r, pitch=5, cell=4, lon0=22, lat0=20, clouds=0.07, dither=0.55,
                  seed=3, drift=3.0, brand=0.22, light=(-0.62, 0.58, 0.53)):
    """Globe whose lower-right quarter is quantised into embedding cells.

    (cx, cy) is the pixel corner at the globe centre. Cells near the rim drift outward and
    some take brand colours, so the quarter reads as encoding rather than as a grid overlay.
    """
    rng = np.random.default_rng(seed)
    g, disk = render_globe(r, lon0=lon0, lat0=lat0, clouds=clouds, dither=dither, rim=True,
                           outline=None, disk_r=r - 0.2, light=light)
    o_x, o_y = cx - r - 1, cy - r - 1
    full = np.zeros((cv.h, cv.w), bool)
    full[o_y:o_y + g.h, o_x:o_x + g.w] = disk
    quarter = np.zeros_like(full)
    quarter[cy:, cx:] = True
    for y, x in zip(*np.nonzero(full & ~quarter), strict=False):
        cv.put(x, y, g.get(x - o_x, y - o_y))
    # selective outline: soft on the lit side, ink in shadow
    ring = Canvas(cv.w, cv.h)
    ring.a[full] = ring.c("x")
    ring.outline("ink")
    lit = np.array(light[:2], float)
    for y, x in zip(*np.nonzero(ring.a == ring.c("ink")), strict=False):
        if x >= cx and y >= cy:
            continue
        v = np.array([x + 0.5 - cx, cy - (y + 0.5)]) / r
        cv.put(x, y, "sea1" if v @ lit > 0.55 else "ink")
    for yy in range(cy, cy + r + 1, pitch):
        for xx in range(cx, cx + r + 1, pitch):
            if full[yy:yy + cell, xx:xx + cell].sum() < cell * cell * 0.6:
                continue
            col = brighter(g.get(xx - o_x + cell // 2, yy - o_y + cell // 2) or "sea2", 1)
            d = math.hypot(xx + cell / 2 - cx, yy + cell / 2 - cy) / r
            t = max(0.0, (d - 0.55) / 0.45)
            if rng.random() < brand * t * 1.6:
                col = BRAND_CELLS[rng.integers(len(BRAND_CELLS))]
            if rng.random() < 0.10 * t:
                continue  # a few cells have already left
            k = drift * t * t
            ux, uy = (xx + cell / 2 - cx) / (d * r), (yy + cell / 2 - cy) / (d * r)
            cv.rect(xx + round(ux * k), yy + round(uy * k), cell, cell, col)


def orbit(cv, cx, cy, rx, ry, angle, front, disk, color="faint", dash=(2, 3)):
    """Dotted tilted ellipse; `front` selects the half drawn over the globe."""
    a = math.radians(angle)
    seen, order = set(), []
    for k in range(900):
        t = 2 * math.pi * k / 900
        x, y = rx * math.cos(t), ry * math.sin(t)
        p = (round(cx + x * math.cos(a) - y * math.sin(a)),
             round(cy + x * math.sin(a) + y * math.cos(a)))
        if p not in seen:
            seen.add(p)
            order.append((t, p))
    for k, (t, (x, y)) in enumerate(order):
        if (math.sin(t) > 0) != front or (k % sum(dash)) >= dash[0]:
            continue
        if not front and cv.inside(x, y) and disk[y, x]:
            continue
        cv.put(x, y, color)


def title_fill(ch, k, j, metrics):
    if ch == "-":
        return "orange1"
    if k < 5:  # "earth" in a banded teal gradient
        band = j / metrics["base"]
        return "wm_hi" if band < 0.5 else "wm_mid" if band < 0.78 else "wm_lo"
    return "headline"


def wordmark(cv, x, y, word="earth-embedding"):
    glyphs, metrics = build_display()
    xs, width = display_layout(word, glyphs, spacing=3, kern={"rt": -1})
    for k, (ch, gx) in enumerate(zip(word, xs, strict=False)):
        g = glyphs[ch]
        for j in range(g.shape[0]):
            for i in np.nonzero(g[j])[0]:
                cv.put(x + gx + i, y + j, title_fill(ch, k, j, metrics))
    return width, metrics


def code_pill(cv, x, y, parts, pad_x=5, h=13):
    w = code_width(parts, pad_x)
    cv.card(x, y, w, h, fill="cardtint", shadow="shadow", r=2, depth=1)
    cx = x + pad_x
    for t, col in parts:
        cx += draw_text(cv, t, cx, y + 3, col) + 1
    return w


def code_width(parts, pad_x=5):
    return sum(text_width(t) for t, _ in parts) + (len(parts) - 1) + 2 * pad_x


def sparkles(cv, items):
    for x, y, big, col in items:
        cv.sprite(SPARK if big else SPARK_SMALL, x, y, {"#": col, "o": "glint" if big else col})


def _globe_with_orbit(cv, gx, gy, r, rx, ry):
    yy, xx = np.mgrid[0:cv.h, 0:cv.w]
    disk = (xx + 0.5 - gx) ** 2 + (yy + 0.5 - gy) ** 2 <= (r + 1.2) ** 2
    orbit(cv, gx, gy, rx, ry, -15, front=False, disk=disk)
    encoded_globe(cv, gx, gy, r)
    orbit(cv, gx, gy, rx, ry, -15, front=True, disk=disk)


CODE = [(">>> ", "code_dim"), ("get_embedding(", "code_fn"), ('"prithvi"', "code_str"),
        (", spatial, temporal", "code_arg"), (")", "code_fn")]
TAGLINE = "Imagery, places and products → Earth embeddings,"


def banner():
    cv = Canvas(PAGE, 128)
    dx = 25  # centres the 416-px composition on the page grid
    _globe_with_orbit(cv, 70 + dx, 64, 46, 63, 16)
    cv.sprite(SATELLITE_BIG, 119 + dx, 39, SATELLITE_KEY)
    sparkles(cv, [(14 + dx, 14, True, "gold1"), (128 + dx, 16, True, "teal4"),
                  (8 + dx, 100, False, "sky1"), (106 + dx, 6, False, "gold1"),
                  (140 + dx, 120, False, "berry2")])
    tx, ty = 166 + dx, 25
    _, metrics = wordmark(cv, tx, ty)
    y2 = ty + metrics["base"] + 10
    draw_text(cv, TAGLINE, tx, y2, "muted")
    draw_text(cv, "in one Python call.", tx, y2 + 11, "muted")
    code_pill(cv, tx, y2 + 28, CODE)
    # embedding cells drifting from the encoded quarter up toward the code
    for x, y, s, col in [(119, 103, 4, "teal3"), (126, 98, 4, "orange1"), (133, 101, 3, "berry2"),
                         (138, 95, 3, "gold1"), (144, 97, 2, "teal4"), (149, 92, 2, "orange2"),
                         (154, 94, 2, "teal3"), (158, 90, 1, "berry2")]:
        cv.rect(x + dx, y, s, s, col)
    return cv


def banner_mobile():
    W = 252
    cv = Canvas(W, 200)
    _globe_with_orbit(cv, 126, 60, 44, 62, 15)
    cv.sprite(SATELLITE_BIG, 171, 37, SATELLITE_KEY)
    sparkles(cv, [(52, 18, True, "gold1"), (188, 12, True, "teal4"), (60, 92, False, "sky1"),
                  (196, 84, False, "teal4"), (180, 104, False, "berry2")])
    for x, y, s, col in [(172, 96, 3, "orange1"), (178, 101, 2, "teal3"), (184, 97, 2, "gold1")]:
        cv.rect(x, y, s, s, col)
    glyphs, metrics = build_display()
    _, ww = display_layout("earth-embedding", glyphs, spacing=3, kern={"rt": -1})
    ty = 116
    wordmark(cv, (W - ww) // 2, ty)
    y2 = ty + metrics["base"] + 10
    for k, line in enumerate(["Imagery, places and products",
                              "→ Earth embeddings, in one Python call."]):
        draw_text(cv, line, (W - text_width(line)) // 2, y2 + 11 * k, "muted")
    parts = [(">>> ", "code_dim"), ("get_embedding(", "code_fn"), ('"prithvi"', "code_str"),
             (", ...)", "code_arg")]
    code_pill(cv, (W - code_width(parts)) // 2, y2 + 28, parts)
    return cv


# --------------------------------------------------------------------------- diagrams
def arrow_r(cv, x0, x1, y, col="arrow"):
    cv.hline(x0, y, x1 - x0 - 2, col)
    cv.sprite(ARROW_HEAD_R, x1 - 3, y - 2, {"#": col})


def arrow_d(cv, x, y0, y1, col="arrow"):
    cv.vline(x, y0, y1 - y0 - 2, col)
    cv.sprite(ARROW_HEAD_D, x - 2, y1 - 3, {"#": col})


def badge(cv, x, y, letter, fill):
    cv.rect(x, y, 11, 11, fill)
    cv.round_frame(x - 1, y - 1, 13, 13, "spriteline", r=1)
    draw_text(cv, letter, x + 3, y + 2, "ink", font=SMALL_BOLD)


def class_card(cv, x, y, w, h, letter, fill, ico, title, sub):
    cv.card(x, y, w, h)
    icon(cv, ico, x + 7, y + (h - 11) // 2)
    draw_text(cv, title, x + 24, y + 7, "headline", font=SMALL_BOLD)
    draw_text(cv, sub, x + 24, y + 18, "muted")
    badge(cv, x + w - 8, y - 4, letter, fill)


def api_card(cv, x, y, w, h):
    cv.card(x, y, w, h, fill="cardtint")
    top = y + (h - 70) // 2
    t = "shared Python API"
    draw_text(cv, t, x + (w - text_width(t)) // 2, top, "muted")
    cv.hline(x + 6, top + 12, w - 12, "hair")
    t = "get_embedding()"
    draw_text(cv, t, x + (w - text_width(t, SMALL_BOLD)) // 2, top + 20, "code_fn", font=SMALL_BOLD)
    heights = [9, 14, 6, 12, 17, 8, 13, 10]
    cols = ["teal2", "teal3", "teal2", "teal4", "orange1", "teal2", "teal3", "berry2"]
    bx = x + (w - (len(heights) * 6 - 2)) // 2
    base = top + 52
    for k, (hh, col) in enumerate(zip(heights, cols, strict=False)):
        cv.rect(bx + 6 * k, base - hh, 4, hh, col)
    cv.hline(bx - 2, base, len(heights) * 6 + 2, "faint")
    t = ".data + .meta"
    draw_text(cv, t, x + (w - text_width(t)) // 2, base + 6, "code_arg")


def outcome(cv, x, y, ico, title, sub):
    icon(cv, ico, x, y)
    draw_text(cv, title, x + 16, y + 2, "headline", font=SMALL_BOLD)
    draw_text(cv, sub, x + 16, y + 13, "muted")


CLASSES = [("A", "orange2", "image", "Image encoders", "A1–A4 · imagery → features"),
           ("B", "teal4", "pin", "Location encoders", "lon, lat → features"),
           ("C", "berry2", "stack", "Precomputed products", "C1 gridded · C2 sampled")]
OUTCOMES = [("map", "Map & explore", "PCA maps, any region"),
            ("search", "Find similar places", "nearest neighbours"),
            ("learn", "Learn downstream", "classify · regress · segment")]
FOOT = "Classes describe the delivered object, not the architecture."


def how_it_works():
    W, H = PAGE, 146
    cv = Canvas(W, H)
    cw, ch, ys = 156, 30, [12, 50, 88]
    for (letter, fill, ico, title, sub), y in zip(CLASSES, ys, strict=False):
        class_card(cv, 8, y, cw, ch, letter, fill, ico, title, sub)
    ax, aw, ay, ah = 192, 100, 12, 106
    for y in ys:
        arrow_r(cv, 8 + cw + 3, ax - 1, y + ch // 2)
    api_card(cv, ax, ay, aw, ah)
    ox = 318
    for (ico, title, sub), y in zip(OUTCOMES, ys, strict=False):
        arrow_r(cv, ax + aw + 3, ox - 5, y + ch // 2)
        outcome(cv, ox, y + ch // 2 - 6, ico, title, sub)
    draw_text(cv, FOOT, (W - text_width(FOOT)) // 2, H - 14, "muted")
    return cv


def how_it_works_mobile():
    W, H = 232, 352
    cv = Canvas(W, H)
    cw, ch = 200, 30
    x0, y = (W - cw) // 2, 10
    for letter, fill, ico, title, sub in CLASSES:
        class_card(cv, x0, y, cw, ch, letter, fill, ico, title, sub)
        y += ch + 8
    arrow_d(cv, W // 2, y - 4, y + 10)
    aw, ah = 120, 86
    api_card(cv, (W - aw) // 2, y + 12, aw, ah)
    y += 12 + ah + 4
    arrow_d(cv, W // 2, y, y + 14)
    y += 20
    for ico, title, sub in OUTCOMES:
        outcome(cv, x0 + 16, y, ico, title, sub)
        y += 28
    for k, line in enumerate(["Classes describe the delivered object,", "not the architecture."]):
        draw_text(cv, line, (W - text_width(line)) // 2, y + 6 + 11 * k, "muted")
    return cv


def step_card(cv, x, y, w, h, ico, title, code_lines):
    cv.card(x, y, w, h)
    icon(cv, ico, x + 6, y + 7)
    draw_text(cv, title, x + 21, y + 9, "headline", font=SMALL_BOLD)
    for k, line in enumerate(code_lines):
        draw_text(cv, line, x + 7, y + 24 + 11 * k, "code_fn")


def spaced(cv, s, x, y, col, gap=1):
    for ch in s:
        x += draw_text(cv, ch, x, y, col, font=SMALL_BOLD) + 1 + gap
    return x


ROW1 = [("region", "Region or lon/lat", ["load_demo", "get_location_embeddings"]),
        ("cells", "Embedding", ["pca_colors"]),
        ("map", "Spatial map", ["plot_map → PNG"])]
ROW2 = [("table", "Features + labels", ['load_demo("bayarea")']),
        ("split", "Spatial folds", ["west | buffer | east"]),
        ("linear", "Classify + score", ["classify_demo", "plot_classification"])]
ROWS = (("TUTORIALS 1–2  ·  MAP", ROW1), ("TUTORIAL 3  ·  CLASSIFY", ROW2))
FOOT2 = "PCA colors ≠ classes  ·  Bay Area demo ≠ global benchmark"


def demo_workflow():
    W, H = PAGE, 168
    cv = Canvas(W, H)
    x0, gap, h = 8, 20, 48
    w = (W - 2 * x0 - 2 * gap) // 3
    for (label, row), y in zip(ROWS, (8, 82), strict=False):
        spaced(cv, label, x0, y, "muted")
        for k, (ico, title, code) in enumerate(row):
            x = x0 + k * (w + gap)
            step_card(cv, x, y + 14, w, h, ico, title, code)
            if k:
                arrow_r(cv, x - gap + 4, x - 2, y + 14 + h // 2)
    draw_text(cv, FOOT2, (W - text_width(FOOT2)) // 2, H - 14, "muted")
    return cv


def demo_workflow_mobile():
    W = 232
    cv = Canvas(W, 400)
    cw = 200
    x0, y = (W - cw) // 2, 8
    for label, row in ROWS:
        spaced(cv, label, x0, y, "muted")
        y += 14
        for k, (ico, title, code) in enumerate(row):
            h = 24 + 11 * len(code) + 1
            step_card(cv, x0, y, cw, h, ico, title, code)
            y += h
            if k < len(row) - 1:
                arrow_d(cv, W // 2, y + 2, y + 11)
                y += 12
        y += 14
    for k, line in enumerate(["PCA colors ≠ classes", "Bay Area demo ≠ global benchmark"]):
        draw_text(cv, line, (W - text_width(line)) // 2, y + 11 * k, "muted")
    return crop(cv, y + 11 + 8 + 6)


def crop(cv, h):
    out = Canvas(cv.w, h)
    out.names, out.index = cv.names, cv.index
    out.a = cv.a[:h].copy()
    return out


SCENES = {
    "logo": logo,
    "banner": banner,
    "banner-mobile": banner_mobile,
    "how-it-works": how_it_works,
    "how-it-works-mobile": how_it_works_mobile,
    "demo-workflow": demo_workflow,
    "demo-workflow-mobile": demo_workflow_mobile,
}
