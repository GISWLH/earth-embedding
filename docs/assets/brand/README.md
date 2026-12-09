# earth-embedding visual identity

The mark is a pixel-art globe inside vector brackets whose lower-right quarter is
quantised into embedding cells, with a few cells drifting away: Earth, encoded. The banner
tells the same story at a larger scale. The globe uses real Natural Earth coastlines, a
satellite rides a dotted orbit, and the encoded cells stream toward a
`get_embedding(...)` call. The diagrams and README figures reuse the same pixel font,
cards, icons and palette, so every image on the page reads as one family.

Everything is drawn from code on a logical pixel grid. All backgrounds are transparent,
and every asset comes in a light and a dark variant that use the same pixels with
different ink colors. Desktop artwork shares a 466-pixel page width, so pixels appear at
one size throughout the README.

| Asset | Logical size | Light | Dark |
| --- | --- | --- | --- |
| Logo | 32 × 32 | [SVG](logo.svg) · [PNG, 8×](logo.png) | [SVG](logo-dark.svg) |
| README banner | 466 × 128 | [SVG](banner.svg) · [PNG, 4×](banner.png) | [SVG](banner-dark.svg) |
| README banner, narrow screens | 252 × 200 | [SVG](banner-mobile.svg) | [SVG](banner-mobile-dark.svg) |
| How it works | 466 × 146 | [SVG](how-it-works.svg) | [SVG](how-it-works-dark.svg) |
| How it works, narrow screens | 232 × 352 | [SVG](how-it-works-mobile.svg) | [SVG](how-it-works-mobile-dark.svg) |
| Real-data workflow | 466 × 168 | [SVG](demo-workflow.svg) | [SVG](demo-workflow-dark.svg) |
| Real-data workflow, narrow screens | 232 × 375 | [SVG](demo-workflow-mobile.svg) | [SVG](demo-workflow-mobile-dark.svg) |
| Table icons (image, location, product) | 11 × 11 | [image](icon-image.svg) · [pin](icon-pin.svg) · [stack](icon-stack.svg) | same files |
| Social preview | 1280 × 640 px | [PNG](social-preview.png) | — |

SVGs contain one rectangle path per color with `shape-rendering="crispEdges"` and no
fonts, scripts or external references. They stay sharp at any size and render identically
on GitHub and the documentation site. Use `social-preview.png` under GitHub → Settings →
Social preview. The logo PNG suits avatars and favicons.

The README data figures live in [`../readme/`](../readme/): the 22-model gallery, location
encoders at two scales, and the Bay Area PCA and classification figures, each in a light
and a dark variant. Their [provenance](../readme/provenance.json) records the inputs,
hashes and color mapping. Each panel's PCA is computed with the library's own helpers.
For display, PC1 maps to OKLab lightness and PC2/PC3 to hue, with one fixed hue rotation
for every panel. Colors stay independent per panel.

## Rebuild

From the repository root:

```sh
python scripts/render_brand.py                    # logo, banner, diagrams, icons, PNGs
python scripts/render_brand.py --only banner,logo
python scripts/render_readme_figures.py --device cpu
```

`render_brand.py` needs only NumPy and Pillow. `render_readme_figures.py` needs
`.[demo,location]`. It reuses the historical Wuhan grids read by
`scripts/build_comparison_gallery.py`, runs or reuses the location-encoder queries
(cached under `work/gallery-cache`), and reads the bundled Bay Area demo. The archive's
`.npz` blocks are Git LFS pointers in a plain checkout. The script downloads the missing
objects from the repository's public LFS store into `work/lfs-archive` and verifies
their hashes.

The drawing code lives in `scripts/brand/`:

| Module | Contents |
| --- | --- |
| `pixelkit.py` | Indexed canvas, light/dark palettes, the 5 × 7 pixel font and its bold cut, the geometric display face of the wordmark, SVG/PNG export |
| `globe.py` | Orthographic globe: Natural Earth land mask, quantised lighting, ordered dithering, deserts, ice, clouds and specular glint |
| `sprites.py` | Hand-placed satellite, sparkles, 11 × 11 icons and arrow heads |
| `art.py` | Logo, banners and the two diagrams |
| `figkit.py`, `figures.py` | Pixel chrome around data rasters, OKLab display mapping, README figures |
| `land-mask.png` | 0.5° land mask rasterised from Natural Earth 1:50m land, minus large lakes |

The A/B/C labels follow the project's release taxonomy. C2 is a taxonomy category, not
a claim that a particular C2 product is implemented. Downstream tasks describe what users
can build with suitable features and task-specific methods.

## Palette

| Role | Light | Dark |
| --- | --- | --- |
| Headline ink | `#13343b` | `#e9f6f1` |
| Body / muted text | `#24484d` / `#5f7a7c` | `#d7ebe6` / `#93b0ab` |
| Card / tinted card | `#ffffff` / `#f1f8f5` | `#14242a` / `#16302f` |
| Brand teal ramp | `#123f3f` `#1b5e58` `#267b72` `#35a08f` `#6fcfb7` `#b7ecd9` | same |
| Accents | orange `#d9733f`, berry `#ab9bec`, gold `#e8b83f` | same |
| Ocean / land ramps | `#1d3b6e` → `#7fcbe3` / `#1f5a4c` → `#c2df73` | same |

## Credits and licensing

The original earth-embedding artwork, including the pixel fonts, is distributed under
the repository's Apache-2.0 license. The land mask derives from
[Natural Earth](https://www.naturalearthdata.com/) 1:50m physical data, which is in the
public domain. No third-party fonts or images are embedded.
