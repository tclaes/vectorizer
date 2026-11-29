# Vectorizer

A small local web app that turns flat artwork into DTF-print-ready assets:

- a transparent **PNG at 300 DPI** (same pixel size as the source by default),
- a layered, editable **SVG** that preserves color, and
- a **CMYK PDF** for print workflows that do not accept RGB.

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

1. Choose a PNG or JPEG with the file picker, or drop it onto the page (up to 20 MB and 8000 px per side).
2. Pick a print size. The default is **Same as source file**, which keeps the imported pixel dimensions; 30×30 cm, A4, A3 and custom sizes are also available in centimeters.
3. Adjust **Background tolerance** (0–128, default 32) if the cutout is too aggressive or leaves background behind.
4. Adjust **Vector colors** (2–256, default 256) to set the SVG palette; higher values follow the PNG more closely, lower values give simpler paths.
5. Tick **Also create a CMYK PDF** if you need a CMYK file. The transparent RGB PNG and the SVG are always produced, with or without the PDF.
6. Click **Vectorize**, check both previews, then download the SVG, PNG and optionally the CMYK PDF.

The cutout is plain background removal: it removes pixels that match the sampled
background color within the tolerance, plus near-background pixels connected to
the border. For flat art, enclosed pockets of the background color are removed as
holes in the artwork; for textured scans and drawings they are kept, because white
inside the drawing is part of the design. A narrow band
of anti-aliased edge pixels is snapped back to the nearest solid artwork color,
so no gray or dark line around letters survives. Every pixel stays fully opaque —
no color is made semi-transparent, and interior gradients keep their exact RGB.
It is intended for flat art, logos and line art on a plain background; subject
colors close to the background can also be removed, so lower the tolerance if
that happens. White pixels are removed only when they match the sampled
background; white artwork on a dark background is preserved.
The DTF RIP generates the white underbase, so no white underbase is added here.
It is not a photo background remover; that is planned for Phase 2.

## Outputs

- **PNG:** RGBA with a transparent background and 300 DPI metadata. The default
  canvas keeps the source pixel dimensions exactly; an explicit print size
  scales the artwork to fit with its aspect ratio preserved and centered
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
- **CMYK PDF:** a flattened `DeviceCMYK` PDF at the same pixel dimensions,
  generated only when `include_cmyk=true` (the app checkbox is on by default).
  Because CMYK PDF images cannot carry alpha, the artwork is composited onto
  white; use the PNG when transparency is required. The RGB PNG and SVG are
  always included.
- Generated files are kept in a temporary directory for one hour by default.
  Override with `VECTORIZER_OUTPUT_DIR` and `VECTORIZER_OUTPUT_TTL` (seconds).

The DTF RIP software generates the white underbase; this app exports transparent
artwork in the PNG and a print-ready CMYK PDF without a white underbase.

## API

```bash
curl -F "file=@artwork.png" \
     -F "width_cm=30" -F "height_cm=30" \
     -F "tolerance=32" -F "max_colors=256" \
     -F "use_source_size=true" -F "include_cmyk=true" \
     http://localhost:8000/api/vectorize
```

The response contains `svg_url`, `png_url`, `pdf_url` (null when `include_cmyk=false`),
`width_px`, `height_px` and `path_count`. Fetch the URLs to retrieve the generated
files. Set `use_source_size=false` to use `width_cm` and `height_cm` instead.
Invalid inputs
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
