---
hide:
  - navigation
  - toc
---

# Interactive explorer

Drag the curtain to compare two layers over the same ground. Change the layer to switch
between model types, and the grain to merge cells into coarser ones.

<div class="ee" data-explorer>
  <noscript>The explorer needs JavaScript. The static gallery is in the multi-model comparison tutorial.</noscript>
</div>

## How to read it

**Colors belong to one layer.** Each embedding has its own PCA: the first component sets
lightness, the second and third set hue. The same color in two layers does not mean the
same thing, so compare shapes and boundaries instead. Grey marks missing or unscored cells.

**Grain is the smallest cell shown.** *Native* draws each layer on its own grid, from about
9 m for Google Satellite Embedding to 0.25° for Copernicus. Each further step averages the
embedding vectors into larger cells that both sides share, using the colors fitted at
native grain. Nothing is interpolated: a layer that is already coarser than the chosen grain
stays on its native grid and says so.

**Position is confirmed for some encoders only.** The archived Wuhan token grids carry no
orientation metadata. We compared each one, as stored and in its seven flips and turns, with
a georeferenced layer. Eleven of the 16 image encoders match best as stored. SatMAE,
SatMAE++ (both versions), ScaleMAE and SatVision do not, and the explorer marks them.

**This is not a ranking.** The Wuhan layers differ in input, date and spatial support; the
[comparison tutorial](tutorials/model-comparison.md) lists the differences. For location
encoders, cell size is the spacing of the queried coordinates, not a learned resolution.

## Rebuild the data

The layers come from outputs already published in this documentation. To rebuild the images
and `manifest.json` from a checkout:

```bash
python -m pip install -e ".[demo,location]"
python scripts/build_explorer_assets.py
```

The address bar keeps the selected area, layers and grain, so a view can be shared as a link.
