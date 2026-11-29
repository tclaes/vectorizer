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

2. **Flat-art cutout by global color-distance threshold against the border color.** The background color is sampled from the image border, and every pixel within the tolerance becomes transparent — including pockets enclosed by the artwork. A relaxed threshold is additionally flood-filled from the border to catch dark background residue; tiny neutral dark specks are removed globally while larger deliberate dark shapes are preserved. Alternative: flood fill from the border only — rejected because it leaves white gaps inside and between shapes opaque. Edges estimate coverage by projecting each pixel onto a palette of eroded interior subject colors and removing the background contribution, so anti-aliased pixels do not become opaque pale halos or gray lines around white letters; the mask is computed at up to 2000 px and upsampled bilinearly to keep edges smooth. rembg for v1 is also rejected because it needs a model download, is slower, and introduces model-license questions; it is deferred to Phase 2.

3. **Color tracing with stacked layers, a color cap, and a path cap.** The cutout is quantized to at most 16 colors by default, fully transparent pixels are given a neutral RGB before tracing, and paths filled with the removed background color are discarded, and traced fills are snapped back to that palette so the SVG cannot exceed the color cap. The tracer runs in color mode with hierarchical stacking and simplifies until the path cap is met. Alternative: binary-only tracing (Potrace style) — rejected because it cannot preserve full color; unlimited colors — rejected because the SVG becomes hard to edit and screen-print.

4. **Synchronous endpoint with per-request output directory.** `POST /api/vectorize` writes artifacts to a UUID-named temporary directory and returns URLs under `/outputs/{id}/{filename}`. Alternative: inline base64 in the JSON response — rejected because a 3543×3543 PNG would make responses large and hard to cache.

5. **Python 3.13 virtual environment, no Docker in v1.** `pyproject.toml` pins the interpreter and dependencies; CI uses the same version. Alternative: Docker from day one — rejected because the app is local and single-user, and a venv is faster on Apple Silicon with fewer moving parts.

6. **Fixed 300 DPI with a 30×30 cm default.** Print sizes are specified in centimeters and converted as `px = cm × 300 ÷ 2.54`. Artwork is fitted into the target canvas with aspect ratio preserved and transparent padding. A 30×30 cm canvas is 3543×3543 px. DPI is written into the PNG metadata as well as implied by the pixel dimensions.

7. **Model license policy for Phase 2.** Any future cutout model MUST be pinned to one with commercially usable weights (for example `u2netp` or `isnet-general-use`). The rembg default `bria-rmbg` MUST NOT be used because its weights require a paid commercial agreement.

## Risks / Trade-offs

- **Full-color SVG size explosion** → cap the palette at 16 colors and the path count at 500 by default, expose both controls, and document that the PNG is the print master.
- **Cutout can remove parts of the subject that match the background color** → expose a tolerance control and show a preview before download; document that white elements are treated as background for DTF.
- **Python version mismatch on the Mac** → require 3.13 explicitly in README and CI; the 3.14 interpreter present locally is not supported by the Phase 2 model library.
- **Some RIP software ignores DPI metadata** → pixel dimensions encode the print size, and README explains the 300 DPI convention.
- **Temporary artifacts accumulate** → delete outputs after a TTL and clean stale directories on server start.
- **Flat-art cutout is not suitable for photos** → state that limitation in the UI and README; Phase 2 adds model-based cutout.

## Migration Plan

New project, so there is no data migration or deployment rollback. Installation is isolated in `.venv`; removing the directory fully reverses a local install. Future changes to output behavior go through a new OpenSpec change rather than an in-place spec edit.
