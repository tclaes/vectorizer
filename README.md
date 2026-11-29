# Vectorizer

A small local web app that turns flat artwork into DTF-print-ready assets:

- a transparent **PNG at 300 DPI** (default canvas 12×12", 3600×3600 px), and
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
2. Pick a print size. The default is 12×12 inches; A4 and custom sizes are available.
3. Adjust **Background tolerance** (0–128, default 32) if the cutout is too aggressive or leaves background behind.
4. Adjust **Color detail** (2–8, default 4) if the SVG has too many or too few paths.
5. Click **Vectorize**, check both previews, then download the SVG and/or PNG.

The cutout removes the near-uniform color connected to the image border. It is
intended for flat art, logos and line art on a plain background. It is not a
photo background remover; that is planned for Phase 2.

## Outputs

- **PNG:** RGBA with a transparent background and 300 DPI metadata. Artwork is
  scaled to fit the chosen canvas with its aspect ratio preserved and centered
  on transparent padding. A 12×12" canvas is 3600×3600 px. Some RIP software
  ignores DPI metadata; the pixel dimensions still encode the print size.
- **SVG:** layered colored paths approximating the cutout, with a maximum of
  500 paths by default. The trace is simplified until it fits the cap. The SVG
  is editable and scalable, but the PNG remains the faithful print master.
- Generated files are kept in a temporary directory for one hour by default.
  Override with `VECTORIZER_OUTPUT_DIR` and `VECTORIZER_OUTPUT_TTL` (seconds).

The DTF RIP software generates the white underbase; this app only exports the
transparent artwork.

## API

```bash
curl -F "file=@artwork.png" \
     -F "width_in=12" -F "height_in=12" \
     -F "tolerance=32" -F "color_detail=4" \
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
