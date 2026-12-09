"""Render the README data figures into docs/assets/readme/ (light and dark variants).

The figures reuse genuine outputs only: the historical Wuhan grids that
``build_comparison_gallery.py`` mosaics, location-encoder inference on the same query grids
(cached under ``work/gallery-cache``), and the bundled Bay Area demo. PCA colours come from
the library helpers; only their on-screen mapping changes (OKLab: PC1 lightness, PC2/PC3
hue, one fixed hue rotation for every panel). Needs ``.[demo,location]``::

    python scripts/render_readme_figures.py --device cpu

The archive's ``.npz`` blocks are Git LFS pointers in a plain checkout; missing objects are
downloaded from the repository's public LFS store into ``--lfs-cache`` first.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "scripts" / "brand")]

import build_comparison_gallery as source  # noqa: E402
import figures  # noqa: E402
from figkit import HUE_TURN, save_variants  # noqa: E402

ARCHIVE = ROOT / "survey_satellite_embedding/experiments/results/part2_model_map_figure"
LFS_BATCH = "https://github.com/GISWLH/earth-embedding.git/info/lfs/objects/batch"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lfs_pointer(path: Path) -> dict | None:
    head = path.read_bytes()[:200]
    if not head.startswith(b"version https://git-lfs"):
        return None
    fields = dict(line.split(" ", 1) for line in path.read_text().strip().splitlines())
    return {"oid": fields["oid"].split(":", 1)[1], "size": int(fields["size"])}


def materialize(archive: Path, cache: Path) -> Path:
    """Return a directory with real archive files, fetching LFS objects when needed."""
    files = [p for p in archive.rglob("*") if p.is_file()]
    pointers = {p: lfs_pointer(p) for p in files if p.suffix == ".npz"}
    if not any(pointers.values()):
        return archive
    wanted = []
    for path in files:
        target = cache / path.relative_to(archive)
        target.parent.mkdir(parents=True, exist_ok=True)
        pointer = pointers.get(path)
        if pointer is None:
            shutil.copy2(path, target)
        elif not target.exists() or sha256(target) != pointer["oid"]:
            wanted.append((pointer, target))
    for start in range(0, len(wanted), 50):
        batch = wanted[start : start + 50]
        request = urllib.request.Request(
            LFS_BATCH,
            data=json.dumps(
                {"operation": "download", "transfers": ["basic"],
                 "objects": [pointer for pointer, _ in batch]}
            ).encode(),
            headers={"Accept": "application/vnd.git-lfs+json",
                     "Content-Type": "application/vnd.git-lfs+json"},
        )
        response = json.load(urllib.request.urlopen(request))
        actions = {o["oid"]: o["actions"]["download"] for o in response["objects"]}
        for pointer, target in batch:
            action = actions[pointer["oid"]]
            data = urllib.request.urlopen(
                urllib.request.Request(action["href"], headers=action.get("header", {}))
            ).read()
            if hashlib.sha256(data).hexdigest() != pointer["oid"]:
                raise ValueError(f"LFS object hash mismatch for {target}")
            target.write_bytes(data)
    print(f"fetched {len(wanted)} LFS objects into {cache}", flush=True)
    return cache


def pca_grid(embedding) -> np.ndarray:
    """PCA colours exactly as plot_embedding_comparison computes them."""
    from rs_embed.comparison import _grid_array, _pca_rgb

    chw = _grid_array(embedding)
    dim, height, width = chw.shape
    return _pca_rgb(chw.reshape(dim, -1).T).reshape(height, width, 3)


def reference_image(archive: Path) -> np.ndarray:
    """Same crop as build_comparison_gallery: drop the archived panel's white margin."""
    import matplotlib.image as mpimg

    image = mpimg.imread(archive / "original_region_a_block_r01_c01_2x.png")
    ys, xs = np.nonzero(np.ptp(image[..., :3], axis=-1) > 0.02)
    return image[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1, :3]


def bay_area(device: str):
    from earth_embedding import get_location_embeddings
    from earth_embedding.demo import classify_demo, load_demo, pca_colors

    data = load_demo("aef")
    samples = data.samples
    points = samples[["center_lon", "center_lat"]].to_numpy()
    gle = get_location_embeddings("esri_gle", points, device=device, batch_size=128)
    result = classify_demo(data)
    table = result["samples"]
    bay = {
        "row": samples.grid_row.to_numpy(int),
        "col": samples.grid_col.to_numpy(int),
        "lon": points[:, 0],
        "lat": points[:, 1],
        "class_name": table.class_name.to_numpy(dtype=object),
        "prediction": table.prediction.fillna("").astype(str).to_numpy(dtype=object),
        "demo_split": table.demo_split.to_numpy(dtype=object),
    }
    return bay, pca_colors(data.features), pca_colors(gle.data), result["metrics"]


def build(args) -> None:
    archive = materialize(args.archive, args.lfs_cache)
    panels, dims, records = {}, {}, []
    for model in source.IMAGE_MODELS + source.PRODUCT_MODELS:
        embedding, record = source.archive_grid(archive, model)
        chw = np.asarray(embedding.data)
        panels[model] = (pca_grid(embedding), np.isfinite(chw).all(axis=0))
        dims[model] = chw.shape[0]
        records.append({"model": model, "blocks": [b["sha256"] for b in record["blocks"]]})
        print(f"{model}: {chw.shape}", flush=True)
    location, location_records = source.location_grids(args.device, args.cache_dir)
    grids = {}
    for key, embedding in location.items():
        model, area = key.rsplit("_", 1)
        grids[model, area] = pca_grid(embedding)
        dims[model] = embedding.data.shape[0]
    for model in source.LOCATION_MODELS:
        panels[model] = (grids[model, "wuhan"], None)
    bay, aef_rgb, gle_rgb, metrics = bay_area(args.device)

    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    rendered = {
        "gallery": figures.gallery(panels, dims, reference_image(archive)),
        "location-encoders": figures.location_scales(grids, dims),
        "bayarea-pca": figures.bay_pca(bay, aef_rgb, gle_rgb),
        "bayarea-classification": figures.bay_classification(bay, metrics),
    }
    images = {}
    for stem, figure in rendered.items():
        for path in save_variants(figure, str(out / stem), figures.THEMES, fmt="webp").values():
            images[Path(path).name] = sha256(Path(path))
        print(f"wrote {stem}", flush=True)
    provenance = {
        "schema": "earth-embedding-readme-figures-v1",
        "created_utc": datetime.now(UTC).isoformat(),
        "purpose": "README illustration of existing outputs; not a benchmark",
        "script_sha256": sha256(Path(__file__)),
        "pca": "library helpers: rs_embed.comparison._pca_rgb (gallery), "
        "earth_embedding.demo.pca_colors (Bay Area); 2nd-98th percentile stretch",
        "display": {"space": "OKLab", "lightness": [0.40, 0.90], "chroma": 0.13,
                    "hue_rotation_degrees": HUE_TURN, "invalid_cells": "neutral grey"},
        "resampling": "grids are enlarged by nearest neighbour; the two 10 m products and "
        "the Sentinel-2 reference are box-averaged to fit their tiles",
        "historical_manifest_sha256": sha256(archive / "manifest_2x.json"),
        "historical_models": records,
        "location_runs": [
            {k: r[k] for k in ("model", "area", "query_grid_hw", "embedding_sha256")}
            for r in location_records
        ],
        "bayarea_metrics": {k: metrics[k] for k in ("oa", "macro_f1", "balanced_accuracy",
                                                    "scored", "confusion_matrix")},
        "images": images,
    }
    (out / "provenance.json").write_text(json.dumps(provenance, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    parser.add_argument("--lfs-cache", type=Path, default=Path("work/lfs-archive"))
    parser.add_argument("--cache-dir", type=Path, default=Path("work/gallery-cache"))
    parser.add_argument("--output-dir", type=Path, default=Path("docs/assets/readme"))
    parser.add_argument("--device", default="cpu")
    build(parser.parse_args())
