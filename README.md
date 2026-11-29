# Vectorizer

A small local web app that turns flat artwork into DTF-print-ready assets:

- a transparent **PNG at 300 DPI** (default canvas 12×12", 3600×3600 px), and
- a layered, editable **SVG** that preserves color.

Images are processed locally. No account, no upload to a third party.

## Status

This repository is in the planning stage. The approved plan lives in
[`openspec/changes/add-dtf-vectorizer/`](openspec/changes/add-dtf-vectorizer/).
Application code has not been written yet.

## Planned setup

Python 3.13 is required. macOS ships a newer Python that is not supported by
the Phase 2 model library, so install 3.13 explicitly:

```bash
brew install python@3.13
python3.13 -m venv .venv
source .venv/bin/activate
pip install -e .
uvicorn app.main:app --reload
```

Then open <http://localhost:8000>.

## Planned commands

```bash
pytest -q
ruff check .
openspec validate add-dtf-vectorizer --strict
```

## Roadmap

- **v1 (this change):** flat-art cutout, full-color SVG, 300 DPI PNG, minimal UI.
- **Phase 2 (follow-up change):** model-based photo background removal, Docker packaging.

## License

MIT. See [LICENSE](LICENSE). Third-party model licenses are documented separately
when a model is introduced; the app never uses a model whose weights restrict
commercial use.
