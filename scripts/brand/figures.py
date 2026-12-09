"""README data figures: model gallery, location scales and the two Bay Area figures.

Each function takes already computed PCA colours (three components stretched to [0, 1] by
the library's own PCA helpers) and returns a `Figure`. Colours reach the screen through
`pca_display`: PC1 sets OKLab lightness and PC2/PC3 the two opponent hues.
"""
from __future__ import annotations

import numpy as np
from art import PAGE, icon, logo
from figkit import Figure, halo_text, pca_display, to_u8
from pixelkit import DARK, LIGHT, SMALL_BOLD, draw_text, text_width

THEMES = {
    "light": {**LIGHT, "cm0": "#f3f8f6", "cm1": "#dcefe8", "cm2": "#a9dccb", "cm3": "#35a08f",
              "cm4": "#1b5e58", "cmtext": "#24484d", "cmtext_hi": "#ffffff", "nodata": "#c7c7c7"},
    "dark": {**DARK, "cm0": "#182a2e", "cm1": "#1f3a3a", "cm2": "#2a5a52", "cm3": "#35a08f",
             "cm4": "#6fcfb7", "cmtext": "#d7ebe6", "cmtext_hi": "#0b2a30", "nodata": "#c7c7c7"},
}
IMAGE_MODELS = ["remoteclip", "satmae", "satmaepp", "scalemae", "wildsat", "satmaepp_s2_10b",
                "prithvi", "terrafm", "terramind", "satvision", "dofa", "fomo", "thor", "galileo",
                "anysat", "agrifm"]
PRODUCTS = ["gse", "tessera", "copernicus"]
LOCATION = ["satclip", "geoclip", "esri_gle"]
NOTES = {"satvision": "MODIS", "gse": "2021", "tessera": "2024", "copernicus": "0.25°"}
CITIES = [("San Francisco", -122.4194, 37.7749, 1), ("Oakland", -122.2711, 37.8044, -9),
          ("San Jose", -121.8863, 37.3382, -4)]
PIN = [".###.", "#ooo#", "#owo#", "#ooo#", ".#o#.", "..#.."]
CLASS_COL = {"built": "orange1", "vegetation": "land2", "cropland": "gold1", "water": "sea2"}


def panel_rgb(rgb01, valid=None):
    rgb = pca_display(rgb01)
    if valid is not None:
        rgb[~valid] = 0.78  # invalid or padded cells stay neutral grey
    return to_u8(rgb)


def header(cv, x, y, ico, title, sub):
    icon(cv, ico, x, y - 2)
    w = draw_text(cv, title, x + 15, y, "headline", font=SMALL_BOLD)
    draw_text(cv, sub, x + 15 + w + 6, y, "muted")


def tile(fig, rgb, x, y, box, name, info, box_h=None):
    """Bottom-aligned raster with a name and a one-line description under it."""
    bh = box_h or box
    w, h = fig.fit(rgb.shape[0], rgb.shape[1], box, bh)
    fig.raster(rgb, x + (box - w) // 2, y + bh - h, w, h, r=2)
    draw_text(fig.cv, name, x + (box - text_width(name)) // 2, y + bh + 4, "headline")
    draw_text(fig.cv, info, x + (box - text_width(info)) // 2, y + bh + 14, "muted")


def info(dim, shape, note=None):
    return f"{dim}-D · " + (note or f"{shape[0]}×{shape[1]}")


def reading_guide(fig, x, y, w, h):
    cv = fig.cv
    cv.card(x, y, w, h, fill="cardtint", shadow="shadow", r=2, depth=1)
    cx, cy = x + 9, y + (h - 164) // 2
    cv.paste(logo(), cx - 1, cy)
    cy += 40
    draw_text(cv, "How to read", cx, cy, "headline", font=SMALL_BOLD)
    lines = ["one PCA fit per panel", "colors not comparable", "cells never interpolated",
             "qualitative, not a ranking"]
    for k, (t, b) in enumerate(zip(lines, ["teal3", "orange1", "berry2", "gold1"], strict=False)):
        cv.rect(cx, cy + 16 + 11 * k, 3, 3, b)
        draw_text(cv, t, cx + 7, cy + 14 + 11 * k, "text")
    ky, n = cy + 14 + 11 * len(lines) + 8, 40
    u = (np.arange(n) + 0.5) / n
    plane = np.stack(np.meshgrid(u, u[::-1]), -1)
    key = np.concatenate([np.full((n, n, 1), 0.55), plane], -1)
    fig.raster(to_u8(pca_display(key)), cx, ky, n, n, r=2, shadow=None)
    rx = cx + n + 8
    draw_text(cv, "PC2 · PC3", rx, ky + 1, "text")
    draw_text(cv, "→ hue", rx, ky + 11, "muted")
    ramp = np.stack([np.tile(u, (4, 1)), np.full((4, n), 0.5), np.full((4, n), 0.5)], -1)
    fig.raster(to_u8(pca_display(ramp)), rx, ky + 24, w - 18 - n - 8, 5, r=1, shadow=None)
    draw_text(cv, "PC1 → lightness", rx, ky + 33, "muted")
    cv.rect(cx, ky + n + 9, 6, 6, "nodata")
    draw_text(cv, "grey: no data / padding", cx + 10, ky + n + 8, "muted")


def gallery(panels, dims, reference):
    """Sentinel-2 reference, 16 image encoders, 3 products and 3 location encoders.

    ``panels`` maps model IDs to ``(rgb01, valid)``; ``dims`` maps them to feature width.
    """
    T, G = 68, 8                      # tile and gutter
    mx = (PAGE - 6 * T - 5 * G) // 2
    RH = T + 28                       # row pitch: tile, two label lines, gap
    top = 22
    fig = Figure(PAGE, top + 6 * RH)
    cv = fig.cv

    def col(k):
        return mx + k * (T + G)

    header(cv, mx, 6, "image", "Image encoders", "16 models · A1–A4 · 2021 imagery")
    bw = 2 * T + G
    ref = to_u8(reference)
    w, h = fig.fit(ref.shape[0], ref.shape[1], bw, RH + T)
    fig.raster(ref, col(0), top, w, h, r=2, smooth=True)
    draw_text(cv, "Sentinel-2 reference", col(0), top + h + 4, "headline", font=SMALL_BOLD)
    draw_text(cv, "Wuhan · May–Oct 2021", col(0), top + h + 14, "muted")
    gy = top + h + 30
    reading_guide(fig, col(0), gy, bw, top + 4 * RH - 8 - gy)
    for k, m in enumerate(IMAGE_MODELS):
        rgb01, valid = panels[m]
        tile(fig, panel_rgb(rgb01, valid), col(2 + k % 4), top + (k // 4) * RH, T, m,
             info(dims[m], rgb01.shape, NOTES.get(m)))
    y2 = top + 4 * RH + 4
    header(cv, col(0), y2, "stack", "Products", "C1 · gridded, read as-is")
    header(cv, col(3), y2, "pin", "Location encoders", "B · lon, lat only")
    y3, bh = y2 + 17, 54
    for k, m in enumerate(PRODUCTS + LOCATION):
        rgb01, valid = panels[m]
        tile(fig, panel_rgb(rgb01, valid), col(k), y3, T, m,
             info(dims[m], rgb01.shape, NOTES.get(m)), box_h=bh)
    fig.set_height(y3 + bh + 30)
    return fig


def location_scales(grids, dims):
    """Three location encoders on a global and a Wuhan query grid.

    ``grids`` maps ``(model, area)`` to PCA colours; ``dims`` maps models to feature width.
    """
    cw, G = 140, 9
    mx = (PAGE - 3 * cw - 2 * G) // 2
    fig = Figure(PAGE, 400)
    cv = fig.cv
    for k, m in enumerate(LOCATION):
        x = mx + k * (cw + G)
        draw_text(cv, m, x, 4, "headline", font=SMALL_BOLD)
        draw_text(cv, f"{dims[m]}-D", x + text_width(m, SMALL_BOLD) + 6, 4, "muted")
    y = 20
    for area, label, sub in (("global", "Global", "180 × 80 queries · 80°S–80°N"),
                             ("wuhan", "Wuhan", "64 × 48 queries · about 12 × 9 km")):
        cv.rect(mx, y + 3, 3, 3, "teal3" if area == "global" else "orange1")
        w = draw_text(cv, label, mx + 6, y, "text", font=SMALL_BOLD)
        draw_text(cv, sub, mx + 6 + w + 6, y, "muted")
        y += 14
        hmax = 0
        for k, m in enumerate(LOCATION):
            rgb = panel_rgb(grids[m, area])
            w, h = fig.fit(rgb.shape[0], rgb.shape[1], cw, 200)
            fig.raster(rgb, mx + k * (cw + G) + (cw - w) // 2, y, w, h, r=2)
            hmax = max(hmax, h)
        y += hmax + 14
    note = "coordinates in, no imagery · learned geographic priors · colors fitted per panel"
    draw_text(cv, note, (PAGE - text_width(note)) // 2, y, "muted")
    fig.set_height(y + 14)
    return fig


# --------------------------------------------------------------------------- Bay Area
def bay_grid(bay, values, fill):
    shape = (bay["row"].max() + 1, bay["col"].max() + 1)
    out = np.empty(shape + np.shape(fill), dtype=float if np.ndim(fill) else object)
    out[...] = fill
    out[bay["row"], bay["col"]] = values
    return out


def city_cells(bay):
    coslat = np.cos(np.radians(37.8))
    for name, lon, lat, dy in CITIES:
        d = ((bay["lon"] - lon) * coslat) ** 2 + (bay["lat"] - lat) ** 2
        i = int(np.argmin(d))
        if d[i] < 0.02 ** 2:  # nearest cell centre within ~2 km
            yield name, int(bay["row"][i]), int(bay["col"][i]), dy


def annotate_map(fig, bay, x, y, cell, scale=True):
    cv = fig.top
    rows, cols = bay["row"].max() + 1, bay["col"].max() + 1
    for name, r, c, dy in city_cells(bay):
        px, py = x + int((c + 0.5) * cell), y + int((r + 0.5) * cell)
        cv.sprite(PIN, px - 2, py - 5, {"#": "maplabel", "o": "orange2", "w": "maphalo"})
        tw = text_width(name)
        tx = px + 5 if px + 5 + tw < x + cols * cell - 2 else px - 5 - tw
        halo_text(cv, name, tx, py - 4 + dy)
    if scale:
        km = 20
        n = round(km * 1000 / 1280 * cell)  # 1,280 m cells
        bx, by = x + 6, y + rows * cell - 10
        cv.rect(bx - 1, by - 1, n + 2, 4, "maphalo")
        for k in range(4):
            cv.rect(bx + k * n // 4, by, n // 4 + (k == 3), 2,
                    "maplabel" if k % 2 == 0 else "maphalo")
        halo_text(cv, f"{km} km", bx + n + 4, by - 3)
        nx, ny = x + cols * cell - 13, y + 5
        cv.sprite(["..#..", ".###.", "#####"], nx, ny - 1, {"#": "maphalo"})
        cv.sprite(["..#..", ".#.#.", "....."], nx, ny, {"#": "maplabel"})
        halo_text(cv, "N", nx, ny + 4, font=SMALL_BOLD)


def bay_pca(bay, aef_rgb01, gle_rgb01):
    """AEF 2021 and Esri GLE PCA maps of the same 72 x 88 cells."""
    cell = 2
    mw, mh = (bay["col"].max() + 1) * cell, (bay["row"].max() + 1) * cell
    gap, mx, top = 22, 14, 28
    W = 2 * mw + gap + 2 * mx
    fig = Figure(W, top + mh + 24)
    panels = [("AEF 2021", "satellite observations · 64-D", aef_rgb01),
              ("Esri GLE", "coordinates only · 256-D", gle_rgb01)]
    for k, (title, sub, rgb01) in enumerate(panels):
        x = mx + k * (mw + gap)
        draw_text(fig.cv, title, x, 4, "headline", font=SMALL_BOLD)
        draw_text(fig.cv, sub, x, 14, "muted")
        img = bay_grid(bay, pca_display(rgb01), np.array([0.5, 0.5, 0.5]))
        fig.raster(to_u8(img), x, top, mw, mh, r=2)
        annotate_map(fig, bay, x, top, cell, scale=(k == 0))
    note = "color = 3 principal components fitted per map · not land-cover classes"
    draw_text(fig.cv, note, (W - text_width(note)) // 2, top + mh + 9, "muted")
    return fig


def bay_classification(bay, metrics):
    """Reference, out-of-fold prediction and errors (1 cell = 1 px) plus the confusion matrix."""
    mw, mh = bay["col"].max() + 1, bay["row"].max() + 1
    gap, mx, y0, cs = 10, 10, 26, 26
    cls, pred, split = bay["class_name"], bay["prediction"], bay["demo_split"]
    scored = pred != ""
    mxp = mx + 3 * mw + 2 * gap + 16
    fig = Figure(mxp + 30 + 4 * cs + 12, 160)
    cv = fig.cv
    maps = [bay_grid(bay, cls, "bare"),
            bay_grid(bay, np.where(scored, pred, "none"), "none"),
            bay_grid(bay, np.where(scored, np.where(pred == cls, "ok", "bad"), "none"), "none")]
    folds = bay_grid(bay, split, "")
    titles = [("Reference", "WorldCover 2021"), ("Prediction", "held out, 2 folds"),
              ("Errors", "wrong cells")]
    for k, ((t1, t2), src) in enumerate(zip(titles, maps, strict=False)):
        x = mx + k * (mw + gap)
        draw_text(cv, t1, x, 4, "headline", font=SMALL_BOLD)
        draw_text(cv, t2, x, 14, "muted")
        cv.round_rect(x + 1, y0 + 1, mw, mh, "shadow", 2)
        for r in range(mh):
            for c in range(mw):
                v = src[r, c]
                if folds[r, c] == "buffer" and k > 0:
                    col = "hatch" if (r + c) % 4 == 0 else "hatchbg"
                elif k < 2:
                    col = CLASS_COL.get(v, "metal1")
                else:
                    col = {"ok": "hair", "bad": "rose1"}.get(v, "metal1")
                cv.put(x + c, y0 + r, col)
        for cx, cy in ((x, y0), (x + mw - 1, y0), (x, y0 + mh - 1), (x + mw - 1, y0 + mh - 1)):
            cv.put(cx, cy, None)
        if k:
            halo_text(fig.top, "W", x + 3, y0 + 3, font=SMALL_BOLD)
            halo_text(fig.top, "E", x + mw - 8, y0 + 3, font=SMALL_BOLD)
    # legend
    ly, lx = y0 + mh + 10, mx
    for name, col in CLASS_COL.items():
        cv.rect(lx, ly + 1, 6, 6, col)
        lx += 9 + draw_text(cv, name, lx + 9, ly, "text") + 9
    ly, lx = ly + 12, mx
    for k in range(6):
        for j in range(6):
            cv.put(lx + k, ly + 1 + j, "hatch" if (k + j) % 4 == 0 else "hatchbg")
    cv.round_frame(lx - 1, ly, 8, 8, "faint", r=0)
    lx += 9 + draw_text(cv, "buffer, not scored", lx + 9, ly, "text") + 9
    cv.rect(lx, ly + 1, 6, 6, "rose1")
    lx += 9 + draw_text(cv, "wrong", lx + 9, ly, "text") + 9
    cv.rect(lx, ly + 1, 6, 6, "hair")
    draw_text(cv, "correct", lx + 9, ly, "text")
    # confusion matrix, row-normalised (recall) shading
    classes = metrics["classes"]
    cm = np.array(metrics["confusion_matrix"], float)
    recall = cm / cm.sum(1, keepdims=True)
    t = f"OA {metrics['oa']:.1%}"
    draw_text(cv, t, mxp, 4, "headline", font=SMALL_BOLD)
    draw_text(cv, f"macro-F1 {metrics['macro_f1']:.1%}", mxp + text_width(t, SMALL_BOLD) + 6, 4,
              "muted")
    draw_text(cv, f"{metrics['scored']:,} held-out cells", mxp, 14, "muted")
    gx, gy = mxp + 30, y0 + 10
    short = {"built": "built", "vegetation": "veg.", "cropland": "crop", "water": "water"}
    for j, c in enumerate(classes):
        draw_text(cv, short[c], gx + j * cs + (cs - 1 - text_width(short[c])) // 2, gy - 10, "muted")
    for i, c in enumerate(classes):
        draw_text(cv, short[c], gx - 4 - text_width(short[c]), gy + i * cs + 9, "muted")
        for j in range(len(classes)):
            v = recall[i, j]
            lvl = 0 if v < 0.03 else 1 if v < 0.1 else 2 if v < 0.5 else 3 if v < 0.9 else 4
            cv.rect(gx + j * cs, gy + i * cs, cs - 1, cs - 1, f"cm{lvl}")
            tcol = "cmtext_hi" if lvl >= 3 else "cmtext"
            for line, dy in ((f"{int(cm[i, j]):,}", 4), (f"{v:.0%}", 14)):
                draw_text(cv, line, gx + j * cs + (cs - 1 - text_width(line)) // 2,
                          gy + i * cs + dy, tcol)
    foot = "↓ reference   → predicted"
    draw_text(cv, foot, gx + (4 * cs - text_width(foot)) // 2, gy + 4 * cs + 5, "muted")
    return fig
