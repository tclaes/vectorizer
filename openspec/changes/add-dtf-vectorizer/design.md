# Design

## Context

See `proposal.md` for motivation. The project is a greenfield, single-user app that runs on the owner's Mac at `localhost`. The local interpreter is Python 3.14.7, but the model library planned for Phase 2 supports only Python >=3.11,<3.14, so Python 3.13 is pinned from the start. Flat art is the primary input; full color must be preserved in the output.

## Goals / Non-Goals

**Goals:**

- One upload produces two artifacts: a faithful transparent print PNG and an editable layered SVG.
- Make the common case (flat art on a plain background) work without downloading any model.
- Keep the browser page to a single screen with no build step.
- Make every externally visible behavior testable without a running browser.

**Non-Goals:**

- AI photo background removal (Phase 2 follow-up change).
- Docker packaging (Phase 2 follow-up change).
- White underbase generation; the DTF RIP software handles that.
- Batch processing, accounts, cloud hosting, or print-shop integration.
- Exact photographic reproduction in SVG; the PNG is the print master.

## Decisions

1. **Two independent output branches from one decoded image.** The raster branch keeps the original pixels and only changes background and canvas; the vector branch traces the cutout. Canvas scaling resizes premultiplied RGBA with bilinear filtering and unpremultiplies afterwards, so transparent black pixels cannot bleed into semi-transparent edges. Alternative: rasterize the SVG to make the PNG — rejected because tracing is lossy for full-color artwork and would degrade the print master.

2. **Flat-art cutout by global color-distance threshold against the border color.** The background color is sampled from the image border, and every pixel within the tolerance becomes transparent — including pockets enclosed by the artwork. A relaxed threshold is additionally flood-filled from the border to catch near-background residue. Pixels that differ from the background are never globally deleted as specks. A narrow edge band snaps anti-aliased pixels to the nearest solid color sampled from eroded subject interiors, so the sampled background contribution is removed instead of surviving as a dark or gray line. Every visible pixel stays fully opaque and solid subject pixels keep their exact source RGB. Pixels that do not fit a background-to-subject blend are treated as solid, which preserves genuine color boundaries and gradients inside the artwork. Alternative: give edge pixels partial alpha — rejected because gradients and edges turn semi-transparent and appear as pale lines on a light background. rembg for v1 is also rejected because it needs a model download, is slower, and introduces model-license questions; it is deferred to Phase 2.

3. **High-fidelity color tracing with stacked layers and a generous path cap.** The cutout is quantized to at most 256 colors by default and traced in polygon mode with full 8-bit color precision, a small layer difference, and no speckle filtering, with the silhouette inset by one pixel before tracing so approximation stays inside the cutout instead of forming a halo; unsimplified tracing was rejected because vtracer can consume unbounded memory on complex artwork; fully transparent pixels are given a neutral RGB before tracing, paths filled with the removed background color are discarded, and traced fills are snapped back to the palette. The default path cap is 10000 and a trace above the cap is simplified. Callers can lower `max_colors` (for example to 16) when editability matters more than fidelity. Alternative: binary-only tracing (Potrace style) — rejected because it cannot preserve full color; a low default color cap — rejected because it visibly flattens the artwork compared with the PNG.

4. **Synchronous endpoint with per-request output directory.** `POST /api/vectorize` writes artifacts to a UUID-named temporary directory and returns URLs under `/outputs/{id}/{filename}`. Alternative: inline base64 in the JSON response — rejected because a 3543×3543 PNG would make responses large and hard to cache.

5. **Python 3.13 virtual environment, no Docker in v1.** `pyproject.toml` pins the interpreter and dependencies; CI uses the same version. Alternative: Docker from day one — rejected because the app is local and single-user, and a venv is faster on Apple Silicon with fewer moving parts.

6. **300 DPI with source pixel dimensions by default.** The default canvas keeps the imported pixel dimensions unchanged, which also avoids resampling artifacts. Explicit print sizes are specified in centimeters and converted as `px = cm × 300 ÷ 2.54`; artwork is fitted with aspect ratio preserved and transparent padding. A 30×30 cm canvas is 3543×3543 px. DPI is written into the metadata as well as implied by the pixel dimensions.

7. **Model license policy for Phase 2.** Any future cutout model MUST be pinned to one with commercially usable weights (for example `u2netp` or `isnet-general-use`). The rembg default `bria-rmbg` MUST NOT be used because its weights require a paid commercial agreement.

8. **Optional CMYK PDF for print workflows.** A checkbox controls `include_cmyk`, which adds a `DeviceCMYK` PDF at the same pixel dimensions as the PNG; the transparent RGB PNG and SVG are always produced. CMYK PDF images cannot carry alpha, so the PDF is flattened onto white; the PNG remains the transparent master. PNG itself is RGB/RGBA only and is never labeled CMYK.

## Risks / Trade-offs

- **High-fidelity SVG size and editability** → default to a 256-color, 10000-path trace, expose `max_colors` and `max_paths` to lower detail, and document that the PNG is the print master.
- **CMYK PDF loses transparency** → document that the PDF is flattened onto white and keep the PNG as the transparent master; let the user leave the CMYK checkbox off.
- **Cutout can remove parts of the subject that match the background color** → expose a tolerance control and show a preview before download; document that white elements are treated as background for DTF.
- **Anti-aliased edge pixels must be reconstructed** → solid pixels stay byte-identical, and edge RGB is snapped to the nearest solid subject color so no gray line survives; all output pixels stay fully opaque to avoid pale outlines on other backgrounds.
- **Python version mismatch on the Mac** → require 3.13 explicitly in README and CI; the 3.14 interpreter present locally is not supported by the Phase 2 model library.
- **Some RIP software ignores DPI metadata** → pixel dimensions encode the print size, and README explains the 300 DPI convention.
- **Temporary artifacts accumulate** → delete outputs after a TTL and clean stale directories on server start.
- **Flat-art cutout is not suitable for photos** → state that limitation in the UI and README; Phase 2 adds model-based cutout.

## Migration Plan

New project, so there is no data migration or deployment rollback. Installation is isolated in `.venv`; removing the directory fully reverses a local install. Future changes to output behavior go through a new OpenSpec change rather than an in-place spec edit.
