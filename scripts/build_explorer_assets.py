"""Build the tiles and manifest behind the interactive explorer (docs/explorer.md).

Inputs are the outputs already published as static figures: the historical Wuhan grids,
the cached location-encoder runs and the bundled Bay Area demo. No encoder is rerun when
``work/gallery-cache`` exists. Needs ``.[demo,location]``::

    python scripts/build_explorer_assets.py

Every layer is written on its native grid and on a ladder of shared coarser grids. A coarser
cell holds the area-weighted mean of the native vectors it covers, projected on the PCA axes
and stretch fitted to the native grid, so one layer keeps its colours along the ladder. A
ladder step finer than the native grid is never written: nothing is interpolated upwards.
"""

from __future__ import annotations

import argparse
import functools
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "brand")]

import build_comparison_gallery as source  # noqa: E402
import render_readme_figures as readme  # noqa: E402
from figkit import pca_display, to_u8  # noqa: E402

KM_PER_DEGREE = 111.32
NODATA = (0.78, 0.78, 0.78)
LOSSY_ABOVE = 512  # wider rasters are photographic; smaller ones must keep exact cells

# Ladder grids are (rows, columns); each step merges whole cells of the previous one.
WUHAN_LADDER = [(192, 256), (96, 128), (48, 64), (24, 32), (12, 16), (6, 8), (3, 4)]
WORLD_LADDER = [(80, 180), (40, 90), (16, 36), (8, 18)]
BAY_LADDER = [(44, 36), (22, 18), (11, 9)]

# The released product has 0.25 degree cells centred on multiples of 0.25 degrees. The four
# archived queries return exactly the cells this lattice predicts; the north-west one is here.
COPERNICUS_NORTH_WEST = (114.125, 30.875)
COPERNICUS_CELL = 0.25

NAMES = {
    "remoteclip": "RemoteCLIP",
    "satmae": "SatMAE",
    "satmaepp": "SatMAE++",
    "scalemae": "ScaleMAE",
    "wildsat": "WildSAT",
    "satmaepp_s2_10b": "SatMAE++ (S2, 10 bands)",
    "prithvi": "Prithvi",
    "terrafm": "TerraFM",
    "terramind": "TerraMind",
    "satvision": "SatVision",
    "dofa": "DOFA",
    "fomo": "FoMo",
    "thor": "THOR",
    "galileo": "Galileo",
    "anysat": "AnySat",
    "agrifm": "AgriFM",
    "gse": "Google Satellite Embedding",
    "tessera": "Tessera",
    "copernicus": "Copernicus",
    "satclip": "SatCLIP",
    "geoclip": "GeoCLIP",
    "esri_gle": "Esri GLE",
}
INPUTS = {
    "satvision": "MODIS proxy, May–Oct 2021",
    "gse": "Annual product, 2021",
    "tessera": "Annual product, 2024",
    "copernicus": "Fixed product, no requested date",
}
NOTES = {
    "satvision": "Historical MODIS proxy input, not the model's original 14-band recipe.",
    "copernicus": "Only two 0.25° cells reach into this view.",
}
PAGES = {"satmaepp_s2_10b": "satmaepp"}


def overlap(native: int, target: int) -> np.ndarray:
    """(target, native) lengths shared by two uniform partitions of the same axis."""
    n, t = np.arange(native) / native, np.arange(target)[:, None] / target
    return np.clip(np.minimum(n + 1 / native, t + 1 / target) - np.maximum(n, t), 0, None)


def coarsen(values: np.ndarray, grid: tuple[int, int]) -> np.ndarray:
    """Area-weighted mean of finite (H, W, C) cells on a coarser grid; empty cells stay NaN."""
    rows, cols = overlap(values.shape[0], grid[0]), overlap(values.shape[1], grid[1])
    valid = np.isfinite(values).all(axis=-1)
    weight = rows @ valid.astype(float) @ cols.T
    filled = np.where(valid[..., None], values, 0.0)
    total = np.einsum("ti,ijc,uj->tuc", rows, filled, cols, optimize=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(weight[..., None] > 1e-12, total / weight[..., None], np.nan)


def majority(classes: np.ndarray, count: int, grid: tuple[int, int]) -> np.ndarray:
    """Most common class per coarse cell; -1 is ignored, ties take the lowest index."""
    rows, cols = overlap(classes.shape[0], grid[0]), overlap(classes.shape[1], grid[1])
    votes = np.stack([rows @ (classes == k).astype(float) @ cols.T for k in range(count)], -1)
    votes = votes.round(12)
    return np.where(votes.max(-1) > 0, votes.argmax(-1), -1)


def pca_scores(chw: np.ndarray):
    """First three PC scores (H, W, 3) and their 2-98% stretch, as the library computes them."""
    from rs_embed.comparison import _pca_rgb

    dim, height, width = chw.shape
    samples = chw.reshape(dim, -1).T
    valid = np.isfinite(samples).all(axis=1)
    index = np.flatnonzero(valid)
    scale = float(np.abs(samples[index]).max())
    picked = index[np.linspace(0, len(index) - 1, min(len(index), 2048), dtype=int)]
    fit = samples[picked].astype(np.float64) / scale
    mean = fit.mean(axis=0)
    axes = np.linalg.svd(fit - mean, full_matrices=False)[2][:3]
    axes *= np.sign(axes[np.arange(3), np.abs(axes).argmax(axis=1)])[:, None]
    scores = np.full((len(samples), 3), np.nan)
    for start in range(0, len(index), 100_000):
        rows = index[start : start + 100_000]
        scores[rows] = (samples[rows].astype(np.float64) / scale - mean) @ axes.T
    low, high = np.percentile(scores[index], [2, 98], axis=0)
    # The published figures use the library helper; refuse to ship colours that differ.
    expected = _pca_rgb(samples)
    actual = np.clip((scores[index] - low) / (high - low), 0, 1)
    if not np.allclose(actual, expected[index], atol=2e-3):
        raise ValueError("PCA colours no longer match rs_embed.comparison._pca_rgb")
    return scores.reshape(height, width, 3), low, high


def placement(blocks: list[np.ndarray], target: list[np.ndarray]) -> dict:
    """Does the stored orientation match a georeferenced layer better than any flip or turn?

    Linear CKA over all blocks, after removing the per-position mean the blocks share
    (position embeddings would otherwise dominate several token grids).
    """
    turns = {
        "stored": lambda g: g,
        "flip_ns": lambda g: g[::-1],
        "flip_ew": lambda g: g[:, ::-1],
        "rot180": lambda g: g[::-1, ::-1],
        "transpose": lambda g: g.transpose(1, 0, 2),
        "rot90": lambda g: np.rot90(g),
        "rot270": lambda g: np.rot90(g, 3),
        "antitranspose": lambda g: np.rot90(g, 2).transpose(1, 0, 2),
    }

    def standardize(grids):
        stack = np.stack(grids).astype(np.float64)
        flat = (stack - stack.mean(axis=0)).reshape(-1, stack.shape[-1])
        flat -= flat.mean(axis=0)
        deviation = flat.std(axis=0)
        return flat[:, deviation > 1e-6] / deviation[deviation > 1e-6]

    y = standardize(target)
    y = y @ y.T
    scores = {}
    for name, turn in turns.items():
        x = standardize([turn(block) for block in blocks])
        x = x @ x.T
        scores[name] = float((x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum()))
    best_other = max(value for name, value in scores.items() if name != "stored")
    return {
        "confirmed": scores["stored"] > best_other,
        "stored": round(scores["stored"], 3),
        "best_other": round(best_other, 3),
    }


def quarters(grid: np.ndarray) -> list[np.ndarray]:
    row, col = grid.shape[0] // 2, grid.shape[1] // 2
    return [grid[:row, :col], grid[:row, col:], grid[row:, :col], grid[row:, col:]]


class Writer:
    """Writes one raster per (layer, ladder step) and collects the manifest."""

    def __init__(self, output: Path):
        self.output, self.scenes = output, []
        self.pool, self.pending = ThreadPoolExecutor(), []  # WebP encoding dominates the run

    def image(self, rgb: np.ndarray, scene: str, name: str) -> str:
        path = self.output / scene / f"{name}.webp"
        path.parent.mkdir(parents=True, exist_ok=True)
        lossy = rgb.shape[1] > LOSSY_ABOVE
        options = {"quality": 86} if lossy else {"lossless": True, "quality": 100}
        image = Image.fromarray(rgb, "RGB")
        self.pending.append(self.pool.submit(image.save, path, method=6, **options))
        return f"{scene}/{path.name}"

    def finish(self) -> str:
        """Wait for every raster, raising the first encoding error."""
        for job in self.pending:
            job.result()
        self.pool.shutdown()
        size = sum(path.stat().st_size for path in self.output.rglob("*.webp"))
        return f"{len(self.pending)} rasters, {size / 1e6:.2f} MB"

    def ladder(self, scene, name, native, ladder, render):
        """``render(grid)`` colours one step; ``None`` renders the native grid."""
        first = {"src": self.image(render(None), scene, f"{name}-native"), "grid": list(native)}
        steps = []
        for number, grid in enumerate(ladder, start=1):
            if grid == tuple(native):
                steps.append(first)
            elif grid[0] <= native[0] and grid[1] <= native[1]:
                src = self.image(render(grid), scene, f"{name}-{number}")
                steps.append({"src": src, "grid": list(grid)})
            else:
                steps.append(None)
        return [first, *steps]


def pca_layer(writer, scene, key, chw, ladder, **facts):
    scores, low, high = pca_scores(chw)

    def render(grid):
        values = scores if grid is None else coarsen(scores, grid)
        valid = np.isfinite(values).all(axis=-1)
        rgb = pca_display(np.clip((np.nan_to_num(values) - low) / (high - low), 0, 1))
        rgb[~valid] = NODATA
        return to_u8(rgb)

    steps = writer.ladder(scene, key, chw.shape[1:], ladder, render)
    return {"id": key, "dim": int(chw.shape[0]), "colour": "pca", "steps": steps, **facts}


def model_facts(name, kind):
    facts = {"name": NAMES[name], "type": kind, "page": f"models/{PAGES.get(name, name)}/"}
    if kind == "location":
        facts["input"] = "Longitude and latitude only"
        facts["note"] = "Cell size is the query spacing, not a learned resolution."
    else:
        facts["input"] = INPUTS.get(name, "Sentinel-2, May–Oct 2021")
        if name in NOTES:
            facts["note"] = NOTES[name]
    return facts


def metres(value: float) -> str:
    return f"{value:.0f} m" if value < 995 else f"{value / 1000:.1f} km"


def wuhan(writer: Writer, archive: Path, location: dict):
    west, south, east, north = source.WUHAN_BBOX
    width = (east - west) * KM_PER_DEGREE * np.cos(np.radians((south + north) / 2)) * 1000
    height = (north - south) * KM_PER_DEGREE * 1000
    reference = readme.reference_image(archive).astype(np.float64)

    def shade(grid):
        return to_u8(reference if grid is None else coarsen(reference, grid))

    layers = [
        {
            "id": "sentinel2",
            "name": "Sentinel-2 image",
            "type": "reference",
            "input": "True color, May–Oct 2021",
            "steps": writer.ladder("wuhan", "sentinel2", reference.shape[:2], WUHAN_LADDER, shade),
        }
    ]
    gse = np.asarray(source.archive_grid(archive, "gse")[0].data).transpose(1, 2, 0)
    gse_at = functools.cache(lambda size: coarsen(gse, size))  # many models share a grid
    for name in source.IMAGE_MODELS + source.PRODUCT_MODELS:
        kind = "product" if name in source.PRODUCT_MODELS else "image"
        chw = np.asarray(source.archive_grid(archive, name)[0].data)
        facts = model_facts(name, kind)
        if name == "copernicus":
            left, top = COPERNICUS_NORTH_WEST
            rows, cols = chw.shape[1:]
            facts["extent"] = [
                (left - west) / (east - west),
                (north - top) / (north - south),
                (left + cols * COPERNICUS_CELL - west) / (east - west),
                (north - (top - rows * COPERNICUS_CELL)) / (north - south),
            ]
        else:
            # Dense products are compared at 32 x 32; token grids at their own size.
            grid = chw.transpose(1, 2, 0)
            size = (32, 32) if kind == "product" else grid.shape[:2]
            small = coarsen(grid, size) if kind == "product" else grid
            other = coarsen(reference, size) if name == "gse" else gse_at(size)
            facts["placement"] = placement(quarters(small), quarters(other))
        layers.append(pca_layer(writer, "wuhan", name, chw, WUHAN_LADDER, **facts))
        print(f"wuhan/{name}: {chw.shape} {facts.get('placement', '')}", flush=True)
    for name in source.LOCATION_MODELS:
        chw = np.asarray(location[f"{name}_wuhan"].data)
        facts = model_facts(name, "location")
        layers.append(pca_layer(writer, "wuhan", name, chw, WUHAN_LADDER, **facts))
    writer.scenes.append(
        {
            "id": "wuhan",
            "name": "Wuhan",
            "summary": "22 models over the same 11.5 × 8.9 km",
            "size": [width, height],
            "unit": "m",
            "corners": [[west, north], [east, north], [east, south], [west, south]],
            "steps": ["Native", *(metres(width / cols) for _, cols in WUHAN_LADDER)],
            "layers": layers,
        }
    )


def world(writer: Writer, location: dict):
    west, south, east, north = source.GLOBAL_BBOX
    mask = np.asarray(Image.open(ROOT / "scripts/brand/land-mask.png").convert("L"))
    rows = mask.shape[0]
    top, bottom = (round((90 - lat) / 180 * rows) for lat in (north, south))
    land = (mask[top:bottom] > 127).astype(np.float64)[..., None]
    sea_colour, land_colour = np.array([0.80, 0.88, 0.91]), np.array([0.29, 0.45, 0.40])

    def shade(grid):
        share = land if grid is None else coarsen(land, grid)
        return to_u8(sea_colour + share * (land_colour - sea_colour))

    layers = [
        {
            "id": "land",
            "name": "Land and sea",
            "type": "reference",
            "input": "Natural Earth land mask",
            "note": "Coarser cells show the share of land.",
            "steps": writer.ladder("world", "land", land.shape[:2], WORLD_LADDER, shade),
        }
    ]
    for name in source.LOCATION_MODELS:
        chw = np.asarray(location[f"{name}_global"].data)
        facts = model_facts(name, "location")
        layers.append(pca_layer(writer, "world", name, chw, WORLD_LADDER, **facts))
    writer.scenes.append(
        {
            "id": "world",
            "name": "World",
            "summary": "3 location encoders, 80°S to 80°N",
            "size": [east - west, north - south],
            "unit": "°",
            "corners": [[west, north], [east, north], [east, south], [west, south]],
            "steps": ["Native", *(f"{(east - west) / cols:g}°" for _, cols in WORLD_LADDER)],
            "layers": layers,
        }
    )


def bay_area(writer: Writer):
    from rs_embed.demo import CLASS_COLORS, classify_demo, load_demo

    data = load_demo("bayarea")
    table = classify_demo(data)["samples"]
    row, col = table.grid_row.to_numpy(int), table.grid_col.to_numpy(int)
    shape = (int(row.max()) + 1, int(col.max()) + 1)
    if len(table) != shape[0] * shape[1]:
        raise ValueError("The Bay Area demo is no longer a complete grid")
    features = np.full((*shape, data.features.shape[1]), np.nan, dtype=np.float32)
    features[row, col] = data.features

    def corner(r, c, index):
        cell = table[(row == r) & (col == c)].iloc[0]
        return [float(cell[f"lon{index}"]), float(cell[f"lat{index}"])]

    # Cell polygons run SW, SE, NE, NW; scene corners run NW, NE, SE, SW.
    last_row, last_col = shape[0] - 1, shape[1] - 1
    corners = [
        corner(0, 0, 3),
        corner(0, last_col, 2),
        corner(last_row, last_col, 1),
        corner(last_row, 0, 0),
    ]
    u, v = (col + 0.5) / shape[1], (row + 0.5) / shape[0]
    weights = np.stack([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], -1)
    error = np.abs(weights @ np.array(corners) - table[["center_lon", "center_lat"]].to_numpy())
    print(f"bayarea: corner interpolation is within {error.max():.5f} degrees", flush=True)
    if error.max() > 0.005:
        raise ValueError("Bay Area corners do not reproduce the cell centres")

    names = list(CLASS_COLORS)
    palette = np.array(
        [[int(CLASS_COLORS[n][i : i + 2], 16) for i in (1, 3, 5)] for n in names]
        + [[199, 199, 199]],  # index -1
        dtype=np.uint8,
    )

    def class_layer(key, column, **facts):
        classes = np.full(shape, -1)
        classes[row, col] = [names.index(v) if v in names else -1 for v in column.astype(object)]
        grids = {None: classes, **{g: majority(classes, len(names), g) for g in BAY_LADDER}}
        steps = writer.ladder("bayarea", key, shape, BAY_LADDER, lambda g: palette[grids[g]])
        for step, grid in zip(steps, grids.values(), strict=True):
            step["classes"] = "".join("." if k < 0 else str(k) for k in grid.ravel())
        shown = sorted(set(classes.ravel()) - {-1})
        legend = [
            {"code": str(k), "name": names[k], "colour": CLASS_COLORS[names[k]]} for k in shown
        ]
        return {"id": key, "colour": "classes", "legend": legend, "steps": steps, **facts}

    layers = [
        class_layer(
            "worldcover",
            table.class_name,
            name="WorldCover labels",
            type="reference",
            input="ESA WorldCover 2021, grouped majority",
            note="Coarser cells show the most common class.",
        ),
        pca_layer(
            writer,
            "bayarea",
            "aef",
            features.transpose(2, 0, 1),
            BAY_LADDER,
            name=NAMES["gse"],
            type="product",
            input="Official 1.28 km overview, 2021",
            page="models/gse/",
        ),
        class_layer(
            "prediction",
            table.prediction.fillna(""),
            name="Predicted land cover",
            type="prediction",
            input="Logistic regression on the embedding",
            note="Each half is predicted by a model fitted on the other half; "
            "the grey buffer between them is not scored.",
            page="tutorials/real-demos/",
        ),
    ]
    size = [shape[1] * 1280, shape[0] * 1280]
    writer.scenes.append(
        {
            "id": "bayarea",
            "name": "San Francisco Bay",
            "summary": "From embedding to land cover, 92 × 113 km",
            "size": size,
            "unit": "m",
            "corners": corners,
            "steps": ["Native", *(metres(size[0] / cols) for _, cols in BAY_LADDER)],
            "layers": layers,
        }
    )


PRESETS = [
    {"name": "Image and 10 m product", "scene": "wuhan", "left": ["sentinel2", 0],
     "right": ["gse", 0]},
    {"name": "One product, two grains", "scene": "wuhan", "left": ["gse", 0], "right": ["gse", 5]},
    {"name": "0.25° and 10 m products", "scene": "wuhan", "left": ["copernicus", 0],
     "right": ["tessera", 0]},
    {"name": "Image and location encoders", "scene": "wuhan", "left": ["terramind", 0],
     "right": ["satclip", 0]},
    {"name": "Two location encoders", "scene": "world", "left": ["satclip", 0],
     "right": ["geoclip", 0]},
    {"name": "Embedding to land cover", "scene": "bayarea", "left": ["aef", 0],
     "right": ["prediction", 0]},
]  # fmt: skip


def build(args) -> None:
    archive = readme.materialize(args.archive, args.lfs_cache)
    location, records = source.location_grids(args.device, args.cache_dir)
    shutil.rmtree(args.output_dir, ignore_errors=True)
    writer = Writer(args.output_dir)
    wuhan(writer, archive, location)
    world(writer, location)
    bay_area(writer)
    summary = writer.finish()
    manifest = {
        "schema": "earth-embedding-explorer-v1",
        "created_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "purpose": "interactive view of published outputs; not a benchmark",
        "historical_manifest_sha256": readme.sha256(archive / "manifest_2x.json"),
        "location_runs": {f"{r['model']}_{r['area']}": r["embedding_sha256"] for r in records},
        "attribution": "The AlphaEarth Foundations Satellite Embedding dataset is produced by "
        "Google and Google DeepMind. Contains modified Copernicus Sentinel data (2021). "
        "© ESA WorldCover project 2021. Land mask: Natural Earth.",
        "presets": PRESETS,
        "scenes": writer.scenes,
    }
    path = args.output_dir / "manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"wrote {summary}, and {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--archive", type=Path, default=readme.ARCHIVE)
    parser.add_argument("--lfs-cache", type=Path, default=Path("work/lfs-archive"))
    parser.add_argument("--cache-dir", type=Path, default=Path("work/gallery-cache"))
    parser.add_argument("--output-dir", type=Path, default=Path("docs/assets/explorer"))
    parser.add_argument("--device", default="cpu")
    build(parser.parse_args())
