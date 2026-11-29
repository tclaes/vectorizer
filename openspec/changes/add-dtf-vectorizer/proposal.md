# Proposal

## Why

Preparing artwork for DTF transfers means producing clean transparent artwork that scales without pixelation. General-purpose image tools are slow for this one job and tend to output either a lossy PNG or an oversized, unusable SVG. A small local web app makes this single repeatable workflow fast on a Mac.

## What Changes

- Add a local web app that accepts PNG/JPEG artwork and produces a print-ready transparent PNG plus a layered SVG.
- Add a deterministic flat-art cutout that turns a near-uniform background transparent with an adjustable tolerance.
- Add color-preserving vector tracing with a path/color cap so full-color SVGs stay usable.
- Add a single-page browser UI: upload, print-size preset in centimeters (default 30×30 cm), a few controls, preview, and two downloads.
- Add a Python 3.13 venv-based setup, MIT license, and automated ruff/pytest checks.
- Explicitly exclude AI/photo background removal and Docker packaging from this change; they belong to a Phase 2 follow-up change.

## Capabilities

### New Capabilities

- `image-pipeline`: Validates input artwork, produces transparent cutouts, fits artwork to a print canvas, and exports a print PNG and a vector SVG.
- `vectorize-api`: Local HTTP contract for submitting artwork, retrieving generated artifacts, and reporting errors.
- `dtf-ui`: Minimal browser page for uploading artwork, adjusting print and trace options, previewing results, and downloading artifacts.

### Modified Capabilities

None.

## Impact

- New public GitHub repository `tclaes/vectorizer` with the MIT license.
- New Python application under `app/`, tests under `tests/`, static browser assets under `app/static/`.
- New dependencies: FastAPI, uvicorn, Pillow, vtracer, pytest, ruff.
- Processing is local only: no accounts, no external services, and no image uploads to third parties.
