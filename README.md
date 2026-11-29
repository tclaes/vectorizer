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
4. Adjust **Vector colors** (2–256, default 256) to set the SVG palette; higher values follow the PNG more closely, lower values give simpler paths.
5. Click **Vectorize**, check both previews, then download the SVG and/or PNG.

The cutout only changes the alpha channel: every visible pixel keeps the exact
RGB values from the source image. It removes every pixel that matches the
sampled background color within the tolerance, including white pockets enclosed
inside the artwork. Coverage of anti-aliased edges is estimated against the
sampled subject colors, so those pixels become semi-transparent instead of
opaque gray lines; their original colors are never rewritten. Near-background
pixels connected to the border and tiny neutral dark specks are also removed,
so black background residue does not survive the cutout; larger deliberate dark
shapes are preserved. It is intended for flat art, logos and line art on a plain
background; light subject colors close to the background can also be removed, so
lower the tolerance if that happens. White pixels are removed only when they
match the sampled background; white artwork on a dark background is preserved.
The DTF RIP generates the white underbase, so no white underbase is added here.
It is not a photo background remover; that is planned for Phase 2.

## Outputs

- **PNG:** RGBA with a transparent background and 300 DPI metadata. Artwork is
  scaled to fit the chosen canvas with its aspect ratio preserved and centered
  on transparent padding. Resizing uses premultiplied alpha so transparent black
  cannot bleed into edge pixels as a dark fringe. Pixel dimensions are
  `cm × 300 ÷ 2.54`, so a 30×30 cm canvas is 3543×3543 px. Some RIP software
  ignores DPI metadata; the pixel dimensions still encode the print size.
- **SVG:** layered colored paths traced from the cutout with high color detail
  (up to 256 colors and 10000 paths by default) so it follows the PNG closely.
  Paths filled with the removed background color are discarded; a trace that
  exceeds the path cap is simplified. Set `max_colors` (2–256) for a smaller
  palette, for example 16. The SVG is editable and scalable, but the PNG remains
  the faithful print master.
- Generated files are kept in a temporary directory for one hour by default.
  Override with `VECTORIZER_OUTPUT_DIR` and `VECTORIZER_OUTPUT_TTL` (seconds).

The DTF RIP software generates the white underbase; this app only exports the
transparent artwork.

## API

```bash
curl -F "file=@artwork.png" \
     -F "width_cm=30" -F "height_cm=30" \
     -F "tolerance=32" -F "max_colors=256" \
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
