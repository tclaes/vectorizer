# Tasks

## 1. Project scaffold

- [x] 1.1 Add `pyproject.toml` pinning Python 3.13, runtime dependencies, and ruff/pytest configuration; verify `pip install -e .` succeeds in a fresh Python 3.13 virtual environment
- [x] 1.2 Add a GitHub Actions workflow that runs ruff and pytest on Python 3.13; verify the workflow passes on a pushed branch
- [x] 1.3 Document setup and verification commands in `README.md`; verify every documented command runs verbatim from a clean clone

## 2. Image pipeline: validation and cutout

- [x] 2.1 Implement image decoding and input validation from the `image-pipeline` spec; verify unit tests cover PNG, JPEG, unsupported format, 20 MB limit, and 8000 px limit
- [x] 2.2 Implement global color-distance cutout with a configurable tolerance; verify fixture tests assert a transparent background, an opaque subject, and preservation of existing alpha
- [x] 2.3 Document the cutout behavior and tolerance limits in `README.md`; verify a manual run matches the documented behavior

## 3. Image pipeline: canvas and exports

- [x] 3.1 Implement 300 DPI canvas fitting with a 30×30 cm default, aspect ratio preservation, and transparent padding; verify tests confirm 30×30 cm produces 3543×3543 pixels and non-square input is centered
- [x] 3.2 Implement print PNG export with alpha and 300 DPI metadata; verify tests confirm `dpi == (300, 300)` and zero-alpha background pixels
- [x] 3.3 Implement color SVG export with a configurable color cap (default 16), a path cap, and exclusion of background-colored paths; verify tests confirm valid SVG, colored paths, transparent background, palette limit, and path count within the cap
- [x] 3.4 Document output formats, the 300 DPI convention, and the SVG path cap in `README.md`; verify the documented examples reproduce the same artifacts

## 4. API

- [x] 4.1 Add `POST /api/vectorize` with multipart file upload and validated options; verify a `TestClient` success response contains `svg_url`, `png_url`, pixel dimensions, and path count
- [x] 4.2 Add artifact serving with per-request isolation; verify returned URLs serve SVG and PNG content types and an unknown request identifier returns 404
- [x] 4.3 Add time-to-live and startup cleanup for temporary artifacts; verify expired and stale artifacts return 404 after the TTL and after a restart
- [x] 4.4 Add error handling for missing files and invalid options; verify client-error responses name the offending field
- [x] 4.5 Document the endpoint with a `curl` example in `README.md`; verify the example works against the local server

## 5. UI

- [x] 5.1 Build the single page with file picker, drag and drop, 30×30 cm default size preset, tolerance and vector color controls; verify a manual browser check shows correct defaults and the selected file name
- [x] 5.2 Wire the page to the API and render previews, downloads, and errors; verify a browser run downloads `.svg` and `.png` files and shows an error on failure
- [x] 5.3 Verify local-only behavior; confirm the browser network panel shows requests only to localhost during load and processing
- [x] 5.4 Document UI usage in `README.md`; verify a first-time user can follow the steps without extra explanation

## 6. Integration and quality gates

- [x] 6.1 Run an end-to-end smoke test with a sample flat-art image; verify the downloaded PNG is 3543×3543 RGBA at 300 DPI and the SVG parses with colored paths
- [x] 6.2 Run the full quality gate; verify `pytest -q`, `ruff check .`, and `openspec validate add-dtf-vectorizer --strict` all pass

## 7. Print size in centimeters

- [x] 7.1 Switch presets, custom inputs, and the API to centimeters (default 30×30 cm, A4, A3); convert with `cm × 300 ÷ 2.54` at 300 DPI; verify tests and a browser run produce a 3543×3543 px PNG from the default preset

## 8. Remove enclosed background pockets

- [x] 8.1 Remove every background-colored pixel instead of only border-connected ones; verify a fixture with a white pocket fully enclosed by the subject becomes transparent while the subject stays opaque

## 9. Feather cutout edges

- [x] 9.1 Replace the hard alpha cutoff with a soft ramp and color decontamination, computed at higher mask resolution with bilinear upsampling; verify no opaque near-background halo pixels remain on an anti-aliased fixture

## 10. Remove dark background residue and cap SVG colors

- [x] 10.1 Remove relaxed-threshold pixels connected to the border and tiny neutral dark specks while preserving larger deliberate dark artwork; verify a fixture removes small black specks but keeps a dark line
- [x] 10.2 Quantize the tracing input to at most 16 colors by default, neutralize fully transparent RGB, and discard background-colored paths; verify fixtures assert the palette limit and absence of black background paths

## 11. Prevent dark fringes during canvas scaling

- [x] 11.1 Resize premultiplied RGBA with bilinear filtering and unpremultiply afterwards; verify a fixture with transparent black background pixels produces no visible near-black edge pixels on the scaled canvas

## 12. Clean gray letter edges and enforce the SVG palette

- [x] 12.1 Estimate edge coverage from an eroded palette of subject colors instead of a distance ramp; verify white lettering on black has no mid-gray halo pixels
- [x] 12.2 Snap traced SVG fills to the quantized palette; verify a source with many colors produces at most 16 distinct fills

## 13. Preserve source colors and maximize SVG fidelity

- [x] 13.1 Keep solid source RGB unchanged in the cutout and remove only the background; verify a fixture with anti-aliased artwork has byte-identical opaque RGB values
- [x] 13.2 Trace the SVG with full color depth by default (256 colors, 10000 paths, polygon mode); verify a many-color fixture keeps more than 16 distinct fills

## 14. Source-size default, CMYK PDF, and clean letter edges

- [x] 14.1 Use the source pixel dimensions by default while keeping explicit centimeter print sizes available; verify an explicit size still produces 3543×3543 px for 30×30 cm
- [x] 14.2 Generate a DeviceCMYK PDF by default and skip it in RGB mode; verify the API serves it with the PDF content type
- [x] 14.3 Drop semi-transparent neutral gray pixels left by anti-aliased lettering; verify a white-on-black fixture has no visible gray outline

## 15. Background-only edge reconstruction

- [x] 15.1 Remove the neutral-gray deletion and tiny-dark-speck heuristics so non-background pixels are not discarded
- [x] 15.2 Reconstruct semi-transparent edge RGB from exact sampled subject colors while keeping fully opaque pixels byte-identical; verify gray anti-aliased lettering becomes semi-transparent white with no dark line or transparent gap

## 16. Opaque cutout edges and optional CMYK PDF

- [x] 16.1 Replace semi-transparent edge reconstruction with opaque snapping to the nearest solid artwork color; verify no visible pixel is semi-transparent and gray lettering becomes solid white
- [x] 16.2 Trace the SVG without path simplification so its silhouette matches the cutout; verify no traced pixels fall outside the cutout
- [x] 16.3 Replace the color-mode select with a CMYK checkbox while always producing the RGB PNG and SVG; verify the API omits the PDF when the checkbox is off

## 17. Scans and textured drawings

- [x] 17.1 Keep enclosed background-colored regions opaque for textured artwork so white inside a drawing stays part of the design; verify a noisy fixture keeps its enclosed white
- [x] 17.2 Cap SVG tracing resolution for textured artwork so noisy scans finish instead of exhausting memory; verify a many-color fixture traces within the path cap

## Workflow follow-up

- Open a follow-up OpenSpec change for Phase 2: model-based photo cutout using a pinned commercially usable model, Docker packaging, and portrait test fixtures.
- Archive this change after review and verification.
