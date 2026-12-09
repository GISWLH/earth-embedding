"""Pixel-art globe: orthographic Earth with quantised lighting and ordered dithering."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image
from pixelkit import Canvas

HERE = Path(__file__).resolve().parent
_MASK = None

BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0

SEA = ["sea0", "sea1", "sea2", "sea3", "sea4"]
LAND = ["land0", "land1", "land2", "land3", "land4"]
SAND = ["land1", "sand0", "sand1", "sand2", "sand2"]
ICE = ["ice0", "ice0", "ice1", "ice2", "ice2"]

# (lon0, lon1, lat0, lat1): broad dry belts, softened with noise at the edges
DESERTS = [
    (-17, 34, 16, 31), (34, 58, 14, 31), (52, 70, 25, 34), (74, 93, 36, 43), (92, 112, 39, 46),
    (118, 141, -30, -20), (12, 24, -27, -19), (-117, -104, 28, 37), (-72, -68, -26, -18),
]


def land_mask():
    global _MASK
    if _MASK is None:
        _MASK = np.array(Image.open(HERE / "land-mask.png").convert("L")) > 127
    return _MASK


def _hash_noise(p: np.ndarray, seed: int) -> np.ndarray:
    """Smooth 3-D value noise sampled at points p (..., 3)."""
    rng = np.random.default_rng(seed)
    perm = rng.random(4096)

    def h(ix, iy, iz):
        return perm[(ix * 73856093 ^ iy * 19349663 ^ iz * 83492791) % 4096]

    f = np.floor(p).astype(np.int64)
    t = p - f
    t = t * t * (3 - 2 * t)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (t[..., 0] if dx else 1 - t[..., 0]) * (t[..., 1] if dy else 1 - t[..., 1]) * (t[..., 2] if dz else 1 - t[..., 2])
                out = out + w * h(f[..., 0] + dx, f[..., 1] + dy, f[..., 2] + dz)
    return out


def fbm(p, seed, octaves=4):
    v, amp, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        v = v + amp * _hash_noise(p * (2 ** o), seed + o)
        tot += amp
        amp *= 0.5
    return v / tot


def _ortho_inverse(xn, yn, lon0, lat0):
    """Orthographic inverse. xn, yn in [-1, 1], y up. Returns lon, lat in degrees."""
    rho = np.hypot(xn, yn)
    c = np.arcsin(np.clip(rho, 0, 1))
    phi0 = math.radians(lat0)
    with np.errstate(invalid="ignore", divide="ignore"):
        lat = np.arcsin(np.cos(c) * math.sin(phi0) + np.where(rho > 0, yn * np.sin(c) * math.cos(phi0) / rho, 0))
        lon = math.radians(lon0) + np.arctan2(xn * np.sin(c), rho * np.cos(c) * math.cos(phi0) - yn * np.sin(c) * math.sin(phi0))
    return np.degrees(lon), np.degrees(lat)


def render_globe(r: int, lon0=20.0, lat0=18.0, light=(-0.62, 0.58, 0.53), seed=7,
                 clouds=0.13, ss=4, outline="ink", rim=True, dither=0.55, disk_r=None):
    """Return (Canvas, disk_mask). Canvas is (2r+2) square with a 1-px outline margin."""
    n = 2 * r
    mask = land_mask()
    H, W = mask.shape
    L = np.array(light, float)
    L /= np.linalg.norm(L)

    # supersampled land fraction per pixel
    o = (np.arange(ss) + 0.5) / ss
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    land_frac = np.zeros((n, n))
    inside_frac = np.zeros((n, n))
    for oy in o:
        for ox in o:
            xn = (xx + ox - r) / r
            yn = -(yy + oy - r) / r
            ins = xn ** 2 + yn ** 2 <= 1
            lon, lat = _ortho_inverse(xn, yn, lon0, lat0)
            lon = (lon + 180) % 360 - 180
            col = np.clip(((lon + 180) / 360 * W).astype(int), 0, W - 1)
            row = np.clip(((90 - np.nan_to_num(lat)) / 180 * H).astype(int), 0, H - 1)
            land_frac += np.where(ins, mask[row, col], 0)
            inside_frac += ins
    disk = inside_frac >= ss * ss * 0.5
    if disk_r is not None:  # hand-friendly pixel circle
        disk = (xx + 0.5 - r) ** 2 + (yy + 0.5 - r) ** 2 <= disk_r ** 2
    land = disk & (land_frac >= np.maximum(inside_frac, 1) * 0.5)

    # pixel-centre geometry
    xn = (xx + 0.5 - r) / r
    yn = -(yy + 0.5 - r) / r
    zn = np.sqrt(np.clip(1 - xn ** 2 - yn ** 2, 0, 1))
    lon, lat = _ortho_inverse(xn, yn, lon0, lat0)
    lon = (lon + 180) % 360 - 180
    lat = np.nan_to_num(lat)

    # pixel-art cleanup: drop lonely land pixels, fill lonely water pixels
    def neigh(a):
        p = np.pad(a, 1)
        return sum(p[1 + dy:n + 1 + dy, 1 + dx:n + 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)

    nb = neigh(land.astype(int))
    land = (land & (nb >= 2)) | (~land & disk & (nb >= 7))

    # world-space 3-D point for noise
    lr, pr = np.radians(lon), np.radians(lat)
    P = np.stack([np.cos(pr) * np.cos(lr), np.cos(pr) * np.sin(lr), np.sin(pr)], -1)
    edge_noise = fbm(P * 3.5, seed + 11, 3) - 0.5

    desert = np.zeros_like(land)
    for a0, a1, b0, b1 in DESERTS:
        dl = np.minimum(lon - a0, a1 - lon) / 6 + edge_noise * 1.4
        db = np.minimum(lat - b0, b1 - lat) / 4 + edge_noise * 1.4
        desert |= (dl > 0) & (db > 0)
    ice = (lat > 66 + edge_noise * 8) | (lat < -62) | ((lat > 60) & (lon > -60) & (lon < -15))

    # lighting
    nrm = np.stack([xn, yn, zn], -1)
    lam = np.clip((nrm @ L), 0, 1)
    shade = 0.04 + 0.92 * lam ** 1.1
    bay = BAYER4[(np.arange(n)[:, None] % 4), (np.arange(n)[None, :] % 4)]
    lvl = np.clip(np.floor(shade * 4.6 + (bay - 0.5) * dither - 0.1), 0, 4).astype(int)

    cv = Canvas(n + 2, n + 2)
    for j in range(n):
        for i in range(n):
            if not disk[j, i]:
                continue
            k = lvl[j, i]
            if land[j, i]:
                ramp = ICE if ice[j, i] else SAND if desert[j, i] else LAND
            else:
                ramp = ICE if (lat[j, i] < -66 or (lat[j, i] > 80)) else SEA
            cv.put(i + 1, j + 1, ramp[k])

    # specular glint on the sea
    hv = L + np.array([0, 0, 1.0])
    hv /= np.linalg.norm(hv)
    spec = (nrm @ hv) ** 60
    for j, i in zip(*np.nonzero(disk & ~land & (spec > 0.55)), strict=False):
        cv.put(i + 1, j + 1, "sea4" if spec[j, i] < 0.8 else "ice2")

    # clouds with a soft cast shadow
    if clouds:
        cn = fbm(P * np.array([5.5, 5.5, 9.0]), seed, 4)
        band = 0.08 * np.cos(np.radians(lat) * 6)
        val = cn + band
        cl = disk & (val > np.quantile(val[disk], 1 - clouds))
        cl &= neigh(cl.astype(int)) >= 2
        for j, i in zip(*np.nonzero(cl), strict=False):
            jj, ii = j + 1, i + 1
            if 0 <= jj < n and 0 <= ii < n and disk[jj, ii] and not cl[jj, ii]:
                cur = cv.get(ii + 1, jj + 1)
                for ramp in (SEA, LAND, SAND, ICE):
                    if cur in ramp:
                        cv.put(ii + 1, jj + 1, ramp[max(ramp.index(cur) - 1, 0)])
        for j, i in zip(*np.nonzero(cl), strict=False):
            cv.put(i + 1, j + 1, "cloud1" if lvl[j, i] >= 2 else "cloud0" if lvl[j, i] >= 1 else "ice0")

    # lit rim (atmosphere) on the light side, inside the disk edge
    if rim:
        inner = disk & np.roll(disk, 1, 0) & np.roll(disk, -1, 0) & np.roll(disk, 1, 1) & np.roll(disk, -1, 1)
        edge = disk & ~inner
        facing = (xn * L[0] + yn * L[1]) > 0.25
        for j, i in zip(*np.nonzero(edge & facing), strict=False):
            cv.put(i + 1, j + 1, "sea4" if not land[j, i] else "land4")
    if outline:
        cv.outline(outline)
    full = np.zeros((n + 2, n + 2), bool)
    full[1:-1, 1:-1] = disk
    return cv, full
