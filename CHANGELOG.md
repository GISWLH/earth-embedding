# Changelog

All notable changes to `earth-embedding` are documented here. Earlier entries retain the upstream `rs-embed` history.

The project keeps this changelog as the canonical release record. GitHub Releases should summarize the same versioned changes rather than introducing a second source of truth.

The format is based on Keep a Changelog, and the project follows Semantic Versioning with extra care around model and embedding semantics.

## [Unreleased]

### Interactive explorer

- Add an [interactive explorer](docs/explorer.md) to the documentation: a curtain between
  two layers of the same area, with every model type selectable on each side and a grain
  control that averages native vectors into shared coarser cells. It covers the 22-model
  Wuhan region, the global location encoders and the Bay Area land-cover demo.
- Add `scripts/build_explorer_assets.py`, which derives the images and manifest from outputs
  already published here. It also tests the stored orientation of each archived Wuhan grid;
  SatMAE, both SatMAE++ configurations, ScaleMAE and SatVision are marked as unconfirmed.

### Visual identity, complete demo grid and repository layout

- Replace the README header with a pixel-art banner and introduce a matching logo
  (a Natural Earth globe in vector brackets whose lower-right quarter is quantised into
  embedding cells); redraw the "how it works" and real-data workflow diagrams in the same
  style. All artwork is drawn from code (`scripts/render_brand.py`, `scripts/brand/`)
  as crisp transparent SVGs with light, dark and narrow-screen variants.
- Redesign the README figures (`scripts/render_readme_figures.py`): the 22-model gallery
  becomes a grouped contact sheet with a reading guide, and the location-encoder and Bay
  Area figures use the same pixel chrome. PCA colors use the library helpers and are
  displayed in OKLab (PC1 lightness, PC2/PC3 hue); provenance is recorded alongside.
- Rebuild the Bay Area demo as a complete 72 × 88 whole-cell grid (6,336 cells) on the
  official AEF overview grid. The previous lon/lat-box selection clipped the rotated
  UTM grid and left ocean no-data holes, so maps had ragged, missing edges.
- `classify_demo` now uses two spatial folds (west ⇄ east, 7.68 km buffer) with a
  class-balanced logistic regression, so every scored cell has a held-out prediction:
  OA 93.64%, macro-F1 91.64% on 5,806 cells. Results expose `estimators` per fold and
  a `predicted_by` column.
- `plot_map` draws complete grids as one seamless curvilinear mesh cropped to the
  inner frame and labels ticks exactly in degrees; `plot_classification` uses a
  single-row layout with a shared legend and a recall-normalized confusion matrix.
- `plot_embedding_comparison` uses constrained layout and sizes each row to its
  panels, removing the empty bands under wide global maps.
- Reorganize the repository: research planning notes move to
  `survey_satellite_embedding/notes/`, unused legacy images are removed, and the
  README is restructured (English, Chinese, Japanese) around install, quickstart,
  gallery, tutorials and the model catalog.
- Add `scripts/optimize_images.py` and compress committed figures and notebook outputs.

### Earlier unreleased changes

- Add multi-model extraction and comparison figures through `compare_embeddings`
  and `plot_embedding_comparison`, including explicit failure panels and bounded
  model-runtime retention.
- Add a real 22-model Wuhan gallery, regional location-encoder comparisons,
  a runnable comparison script/notebook, and linked Hugging Face/model resources.
- Put the shared `get_embedding(model, spatial=..., temporal=..., output=...)`
  workflow first in the README and documentation.
- Fix SatCLIP ignoring `grid_step_m`, `max_grid_points`, and `batch_size`.
  All three location encoders now share bounded cell-centre grids. SatCLIP's
  default query spacing changes from 10 m to 1,000 m to match the other location
  adapters; explicit parameters and legacy environment overrides remain available.
- Add checksummed real regional AEF/WorldCover samples (San Francisco Bay Area, 5933 cells), ID-safe loading, PCA mapping, a buffered
  spatial CPU classification demo, and four executed guided notebooks.
- Publish regenerated maps, measured downstream metrics, editable workflow artwork,
  and matching English, Chinese and Japanese quickstarts.

### Earth Embedding extension (0.2.0 development)

- Rename the GISWLH repository and distribution to `earth-embedding`; add `earth_embedding` imports and the `earth-embedding` CLI while preserving `rs_embed` and `rs-embed` compatibility.
- Add location-only APIs for SatCLIP, GeoCLIP and Esri Global Location Encoder; keep paper-benchmarked systems distinct from newly integrated models.
- Run Esri GLE directly in PyTorch with its official lightweight weights, SHA-256-verified downloads, local checkpoint support and offline caching; remove the ArcGIS/ArcPy runtime requirement.
- Add direct AEF GCS index selection, COG sampling, signed-int8 dequantization and mask handling without Earth Engine authentication.
- Introduce English, Simplified Chinese and Japanese project guides, original editable Excalidraw artwork, explicit upstream attribution and model-validation evidence.
- Add weight-free `models` and `describe` CLI commands.
- Verify contract tests with an empty offline model cache, provide source-install dependency hints, and preserve document readability on narrow screens.

### Changed

- `GEEProvider` initialization now prefers an explicit Google Cloud project when one is provided via `project=...`, `EE_PROJECT`, or `GOOGLE_CLOUD_PROJECT`, but no longer hard-requires rs-embed callers to pass one explicitly. When no project is supplied, rs-embed now lets `ee.Initialize()` and `geemap.ee_initialize()` resolve Earth Engine's configured default project first, while still surfacing a clear error message when authentication is missing or no usable Cloud/quota project is configured.

### Fixed

- `BBox.validate()` now enforces geographic bounds: longitudes must be in `[-180, 180]` and latitudes in `[-90, 90]`. Out-of-range coordinates previously passed validation and caused confusing downstream errors from the GEE provider.
- `describe_model()` now returns a cached copy of the embedder's `describe()` output instead of instantiating a new embedder class on every call. The cache is keyed by canonical model name and is cleared by `reset_runtime()`. The returned dict is always a shallow copy so callers cannot mutate the cached entry.
- `fetch_api_side_inputs()` now wraps per-spatial fetch errors in a `ModelError` that includes the spatial index and the original exception, making it easier to pinpoint which location caused a failure when running `get_embeddings_batch()` with `input_prep="tile"` or `"auto"`.
- `run_embedding_request()` now uses `strict=True` in the `zip` of spatials and prefetched inputs. A length mismatch between the two lists now raises immediately instead of silently truncating the result.
- Loading checkpoint arrays during combined-export resume now emits a `warnings.warn` instead of silently swallowing the exception. Users will see a clear message indicating that array loading failed and that all inputs will be re-fetched.
- `_write_per_item_chunk` no longer accesses the private `_shutdown` attribute of `ThreadPoolExecutor` to guard against double-shutdown. The outer `finally` block now relies on the documented idempotency of `ThreadPoolExecutor.shutdown()` instead, removing a fragile dependency on CPython internals that could break on future Python versions.
- `sensor_key()` no longer applies `int()` truncation to `scale_m` and `cloudy_pct` when building the embedder instance cache key. Previously, float values such as `10.1` and `10.9` were both mapped to `10`, allowing two sensors with different resolutions to share a cached embedder instance incorrectly. The raw field values are now used directly.
- `_run_per_item` now closes all progress bars (main and per-model) inside the `finally` block of the chunk-pipeline loop. Previously the cleanup ran after the `try/finally`, so an unhandled exception (e.g. `continue_on_error=False`) would leave progress bars open and leak display resources in notebook environments.

## [0.1.2] - 2026-04-03

This release rolls up upstream-alignment work and correctness fixes that may change default embedding behavior for some model adapters compared with `0.1.1`. Users who need strict reproducibility across versions should review the model-specific changes below and pin explicit options where needed.

### Changed

- Standardised NumPy docstrings across all public functions and classes in `export.py`, `inspect.py`, `writers.py`, and the `tools/` and `providers/` layers. No behaviour changes.

### Added

- Versioned documentation with a version selector powered by `mike` and MkDocs Material. Each release tag deploys a pinned version; pushes to `main` update a `dev` alias. The `mike`, `mkdocs-material`, and `pymdown-extensions` packages are now included in the `[dev]` optional group.

- `load_export(path)` reader API that loads any export produced by `export_batch(...)` — both combined (single file) and per-item (directory) layouts — and returns a structured `ExportResult`. Failed points are NaN-filled rather than dropped, partial model runs are surfaced via `status="partial"`, and `ExportResult.embedding(model)` provides a typed shortcut to the embedding array.

### Changed

- `anysat` now defaults `grid` output to native `dense` features while keeping pooled output on patch-grid pooling by default, with new AnySat-specific switches for `grid_feature_mode` (`dense`/`patch`) and `pooled_source` (`patch`/`tile`).
- `galileo` now aligns more closely with the upstream NASA Harvest runtime: `grid` output prefers Galileo's own patch-level token averaging path, automatic NDVI derivation has been removed, and the default normalization mode is now `none` with an `official_stats` option for upstream pretraining statistics.
- `satvision_toa` now uses the vendored official SatVision runtime as its only model path and narrows provider-side preprocessing to the default MODIS proxy route (`MOD09GA` reflectance + `MOD21A1D` thermal proxy). Custom collections are no longer treated as implicit GEE fallbacks; callers should pass calibrated `input_chw` directly for non-default inputs.

### Fixed

- `device="auto"` now correctly selects MPS on Apple Silicon instead of silently falling back to CPU. Follows the PyTorch-recommended priority (`cuda > mps > cpu`), giving an approximately 4x speedup on Apple M-series hardware for all API calls that use the default device.
- `galileo` month overrides now use the official zero-based month indexing expected by Galileo embeddings, fixing the previous one-month offset in `RS_EMBED_GALILEO_MONTH`.
- `satvision_toa` `grid` output now consistently extracts spatial features from the official-style SwinV2 path instead of misinterpreting pooled vectors as token grids, and the tightened fetch path records explicit proxy provenance in metadata.
- `scalemae` now follows the official feature-extraction path more closely: the adapter unwraps common `rshf` wrappers to call the nested ScaleMAE backbone's `forward_features(...)` instead of falling back to wrapper `forward()`, uses ImageNet eval preprocessing (`Resize(short side) + CenterCrop + Normalize`) with effective post-preprocess `input_res_m`, and fixes the declarative input metadata to reflect raw Sentinel-2 SR inputs plus adapter-managed preprocessing.
- `satmaepp` and `satmaepp_s2_10b` now align more closely with the official SatMAE++ preprocessing paths. The RGB adapter now defaults to `rgb` channel order for the published fMoW-RGB checkpoint and no longer pre-resizes provider/input overrides before the official eval transform, while the Sentinel-2 10-band adapter no longer sanitizes inputs with adapter-side `clip` / `nan_to_num` before the source-style `SentinelNormalize -> ToTensor -> Resize(short side) -> CenterCrop` pipeline.

## [0.1.1] - 2026-04-01

### Added

- Automated pull request changelog enforcement with a `skip-changelog` escape hatch for docs, tests, CI, and other internal-only changes.
- Tag-driven GitHub Release publishing that uses the matching `CHANGELOG.md` section as the release notes.
- Trusted Publishing release automation for PyPI and TestPyPI, including a manual TestPyPI dry run and install smoke test.

### Changed

- The contribution and release workflow now treats `CHANGELOG.md` as the canonical source for user-visible release notes.
- The tag-triggered release flow now validates `src/rs_embed/_version.py`, publishes to PyPI, and only then creates the GitHub Release.
- The tag-triggered release flow now validates the matching `CHANGELOG.md` entry before publishing to PyPI, so a missing release-notes section fails early instead of after package upload.
- The base package installation now includes the Copernicus GeoTIFF runtime (`tifffile` and `imagecodecs`) instead of requiring a separate extra.
- The public docs now default to `pip install rs-embed` for published releases while keeping editable installs documented for repository development.

### Deprecated

### Removed

### Fixed

- The TestPyPI smoke test now verifies package importability and the `rs-embed` CLI entry point, not just installability and version metadata.

## [0.1.0] - 2026-03-31

### Added

- Initial public alpha release of `rs-embed`.
- Unified ROI to embedding API centered on `get_embedding(...)`, `get_embeddings_batch(...)`, `export_batch(...)`, and `inspect_provider_patch(...)`.
- Support for precomputed embedding products including `tessera`, `gse`, and `copernicus`.
- Support for on-the-fly model adapters including `satmae`, `satmaepp`, `satmaepp_s2_10b`, `prithvi`, `scalemae`, `remoteclip`, `dofa`, `satvision`, `anysat`, `galileo`, `wildsat`, `fomo`, `terramind`, `terrafm`, `thor`, and `agrifm`.
- Documentation site covering quickstart, model behavior, API contracts, and extension guidance.

[Unreleased]: https://github.com/cybergis/rs-embed/compare/v0.1.2...HEAD
[0.1.2]: https://github.com/cybergis/rs-embed/releases/tag/v0.1.2
[0.1.1]: https://github.com/cybergis/rs-embed/releases/tag/v0.1.1
[0.1.0]: https://github.com/cybergis/rs-embed/releases/tag/v0.1.0
