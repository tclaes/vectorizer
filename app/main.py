"""Local HTTP application for vectorizing DTF artwork."""

from __future__ import annotations

import os
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.pipeline.errors import InvalidUploadError
from app.pipeline.export import MAX_COLORS, MAX_PATHS
from app.pipeline.service import ProcessOptions, process_image
from app.pipeline.validate import decode_upload
from app.store import ArtifactStore

STATIC_DIR = Path(__file__).parent / "static"
OUTPUT_ROOT = Path(os.getenv("VECTORIZER_OUTPUT_DIR", Path(tempfile.gettempdir()) / "vectorizer"))
OUTPUT_TTL = int(os.getenv("VECTORIZER_OUTPUT_TTL", "3600"))

store = ArtifactStore(OUTPUT_ROOT, OUTPUT_TTL)


@asynccontextmanager
async def lifespan(_: FastAPI):
    store.cleanup_expired()
    yield


app = FastAPI(title="Vectorizer", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class VectorizeResponse(BaseModel):
    svg_url: str
    png_url: str
    pdf_url: str | None = None
    width_px: int
    height_px: int
    path_count: int


def _validate_options(
    width_cm: float,
    height_cm: float,
    tolerance: int,
    max_colors: int,
    max_paths: int,
    color_mode: str,
) -> None:
    limits = (
        ("width_cm", width_cm, 1, 100),
        ("height_cm", height_cm, 1, 100),
        ("tolerance", tolerance, 0, 128),
        ("max_colors", max_colors, 2, MAX_COLORS),
        ("max_paths", max_paths, 1, MAX_PATHS),
    )
    for name, value, minimum, maximum in limits:
        if not minimum <= value <= maximum:
            raise HTTPException(
                status_code=422, detail=f"{name} must be between {minimum} and {maximum}"
            )
    if color_mode not in {"rgb", "cmyk"}:
        raise HTTPException(status_code=422, detail="color_mode must be 'rgb' or 'cmyk'")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/vectorize", response_model=VectorizeResponse)
async def vectorize(
    file: UploadFile = File(...),
    width_cm: float = Form(30.0),
    height_cm: float = Form(30.0),
    tolerance: int = Form(32),
    max_colors: int = Form(256),
    max_paths: int = Form(10000),
    use_source_size: bool = Form(True),
    color_mode: str = Form("cmyk"),
) -> VectorizeResponse:
    _validate_options(width_cm, height_cm, tolerance, max_colors, max_paths, color_mode)
    data = await file.read()
    try:
        image = decode_upload(data)
    except InvalidUploadError as exc:
        raise HTTPException(status_code=422, detail=f"{exc.field}: {exc.message}") from exc

    options = ProcessOptions(
        tolerance=tolerance,
        width_cm=width_cm,
        height_cm=height_cm,
        max_colors=max_colors,
        max_paths=max_paths,
        use_source_size=use_source_size,
        color_mode=color_mode,
    )
    result = process_image(image, options)
    job_id = store.create_job()
    svg_url = store.write(job_id, "artwork.svg", result.svg.encode("utf-8"))
    png_url = store.write(job_id, "artwork.png", result.png)
    pdf_url = store.write(job_id, "artwork.pdf", result.pdf) if result.pdf else None
    return VectorizeResponse(
        svg_url=svg_url,
        png_url=png_url,
        pdf_url=pdf_url,
        width_px=result.width_px,
        height_px=result.height_px,
        path_count=result.path_count,
    )


@app.get("/outputs/{job_id}/{filename}")
def get_artifact(job_id: str, filename: str) -> FileResponse:
    if not store.is_valid_id(job_id) or filename not in {
        "artwork.svg",
        "artwork.png",
        "artwork.pdf",
    }:
        raise HTTPException(status_code=404, detail="Artifact not found")
    if store.is_expired(job_id):
        store.remove(job_id)
        raise HTTPException(status_code=404, detail="Artifact not found")

    path = store.job_dir(job_id) / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Artifact not found")
    media_types = {
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".pdf": "application/pdf",
    }
    media_type = media_types[Path(filename).suffix]
    return FileResponse(path, media_type=media_type)
