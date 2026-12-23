"""The documentation explorer: published manifest, rasters and grain arithmetic."""

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).parents[1]
ASSETS = ROOT / "docs" / "assets" / "explorer"


@pytest.fixture(scope="module")
def manifest():
    return json.loads((ASSETS / "manifest.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def builder():
    pytest.importorskip("matplotlib")
    pytest.importorskip("PIL")
    before = list(sys.path)
    path = ROOT / "scripts" / "build_explorer_assets.py"
    spec = importlib.util.spec_from_file_location("build_explorer_assets", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    yield module
    sys.path[:] = before


def test_every_raster_matches_its_declared_grid(manifest):
    image = pytest.importorskip("PIL.Image")
    used = set()
    for scene in manifest["scenes"]:
        for layer in scene["layers"]:
            assert len(layer["steps"]) == len(scene["steps"])
            native = layer["steps"][0]["grid"]
            for step in filter(None, layer["steps"]):
                used.add(step["src"])
                with image.open(ASSETS / step["src"]) as raster:
                    assert list(raster.size) == step["grid"][::-1]
                # A coarser step may never subdivide the native grid.
                assert step["grid"][0] <= native[0] and step["grid"][1] <= native[1]
                if "legend" in layer:
                    assert len(step["classes"]) == step["grid"][0] * step["grid"][1]
    assert used == {path.relative_to(ASSETS).as_posix() for path in ASSETS.rglob("*.webp")}


def test_catalog_is_complete_and_examples_resolve(manifest):
    from rs_embed.embedders.catalog import MODEL_SPECS

    scenes = {scene["id"]: scene for scene in manifest["scenes"]}
    wuhan = {layer["id"] for layer in scenes["wuhan"]["layers"]}
    assert wuhan - {"sentinel2"} == set(MODEL_SPECS)
    for preset in manifest["presets"]:
        scene = scenes[preset["scene"]]
        for side in ("left", "right"):
            layer, grain = preset[side]
            assert layer in {item["id"] for item in scene["layers"]}
            assert 0 <= grain < len(scene["steps"])


def test_coarsening_is_an_area_weighted_mean(builder):
    values = np.arange(16, dtype=float).reshape(4, 4, 1)
    np.testing.assert_allclose(builder.coarsen(values, (2, 2))[..., 0], [[2.5, 4.5], [10.5, 12.5]])
    # Grids that do not nest still split cells by area and keep the overall mean.
    uneven = builder.coarsen(np.array([[[0.0], [3.0], [6.0]]]), (1, 2))
    np.testing.assert_allclose(uneven[0, :, 0], [1.0, 5.0])


def test_missing_cells_do_not_dilute_a_coarse_cell(builder):
    values = np.array([[[1.0], [np.nan], [np.nan], [np.nan]]])
    coarse = builder.coarsen(values, (1, 2))[0, :, 0]
    assert coarse[0] == 1.0
    assert np.isnan(coarse[1])


def test_majority_ignores_unscored_cells(builder):
    classes = np.array([[1, -1, 0, 1], [-1, -1, 1, 1], [-1, -1, 2, 0], [-1, -1, 0, 2]])
    np.testing.assert_array_equal(builder.majority(classes, 3, (2, 2)), [[1, 1], [-1, 0]])
