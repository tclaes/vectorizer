# Vectorizer

A small local web app that turns flat artwork into DTF-print-ready assets:

- a transparent **PNG at 300 DPI** (default canvas 30×30 cm, 3543×3543 px), and
- a layered, editable **SVG** that preserves color.

Images are processed locally. No account, no upload to a third party.

## Requirements

Python 3.13. macOS ships a newer Python that is not supported by the Phase 2
model library, so install 3.13 explicitly:

```bash
brew install python@3.13
python3.13 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Run

```bash
uvicorn app.main:app --reload
```

Open <http://localhost:8000>.

## Use the page

1. Choose a PNG or JPEG with the file picker, or drop it onto the page.
2. Pick a print size **in centimeters**. The default is 30×30 cm; A4, A3 and custom sizes are available.
3. Adjust **Background tolerance** (0–128, default 32) if the cutout is too aggressive or leaves background behind.
4. Adjust **Vector colors** (2–64, default 16) to cap the SVG color palette; fewer colors mean simpler paths.
5. Click **Vectorize**, check both previews, then download the SVG and/or PNG.

The cutout removes every pixel that matches the sampled background color within
the tolerance, including white pockets enclosed inside the artwork. Edge pixels
get a soft alpha ramp; coverage is estimated against the sampled subject colors
and the background contribution is removed, so anti-aliased borders do not leave
a gray or pale halo — including gray edge pixels around white letters on dark
artwork. Near-background pixels connected to the border and tiny neutral dark
specks are also removed, so black background residue does not survive the
cutout; larger deliberate dark shapes
are preserved. It is intended for flat art, logos and line art on a plain
background; light subject colors close to the background can also be removed, so
lower the tolerance if that happens. White elements are treated as background
because DTF white is created by the RIP software, not by artwork pixels. It is
not a photo background remover; that is planned for Phase 2.

## Outputs

- **PNG:** RGBA with a transparent background and 300 DPI metadata. Artwork is
  scaled to fit the chosen canvas with its aspect ratio preserved and centered
  on transparent padding. Resizing uses premultiplied alpha so transparent black
  cannot bleed into edge pixels as a dark fringe. Pixel dimensions are
  `cm × 300 ÷ 2.54`, so a 30×30 cm canvas is 3543×3543 px. Some RIP software
  ignores DPI metadata; the pixel dimensions still encode the print size.
- **SVG:** layered colored paths approximating the cutout, using at most 16
  colors and 500 paths by default. Paths filled with the removed background
  color are discarded, and the trace is simplified until it fits the path cap.
  Set `max_colors` (2–64) to change the palette size. The SVG is editable and
  scalable, but the PNG remains the faithful print master.
- Generated files are kept in a temporary directory for one hour by default.
  Override with `VECTORIZER_OUTPUT_DIR` and `VECTORIZER_OUTPUT_TTL` (seconds).

The DTF RIP software generates the white underbase; this app only exports the
transparent artwork.

## API

```bash
curl -F "file=@artwork.png" \
     -F "width_cm=30" -F "height_cm=30" \
     -F "tolerance=32" -F "max_colors=16" \
     http://localhost:8000/api/vectorize
```

The response contains `svg_url`, `png_url`, `width_px`, `height_px` and
`path_count`. Fetch the URLs to retrieve the generated files. Invalid inputs
return a 422 response naming the offending field.

## Verify

```bash
pytest -q
ruff check .
openspec validate add-dtf-vectorizer --strict
```

## Roadmap

- **v1 (this change):** flat-art cutout, full-color SVG, 300 DPI PNG, minimal UI.
- **Phase 2 (follow-up change):** model-based photo cutout using a pinned
  commercially usable model, Docker packaging, and portrait test fixtures.

## License

MIT. See [LICENSE](LICENSE). Third-party model licenses are documented separately
when a model is introduced; the app never uses a model whose weights restrict
commercial use.
