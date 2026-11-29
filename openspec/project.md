# Project: Vectorizer

A small local web app that turns flat artwork into DTF-print-ready assets: a transparent 300 DPI PNG and a layered SVG.

## Stack

- Python 3.13 (pinned; the Phase 2 model library requires <3.14)
- FastAPI + uvicorn for the local HTTP server
- Pillow for raster operations and 300 DPI PNG export
- vtracer for color vector tracing
- Plain HTML/CSS/JS served by FastAPI; no frontend build step
- pytest and ruff for verification

## Conventions

- Application code lives in `app/`, tests in `tests/`, browser assets in `app/static/`.
- Dependencies and tool configuration live in `pyproject.toml`.
- Specs are managed with OpenSpec; active changes live in `openspec/changes/`.
- All work is local to the user's machine; images are never sent to external services.

## Spec organization

- `image-pipeline`: input validation, cutout, canvas fitting, artifact export
- `vectorize-api`: HTTP contract and artifact lifecycle
- `dtf-ui`: browser interaction and privacy constraints
