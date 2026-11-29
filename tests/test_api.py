"""HTTP contract tests."""

from io import BytesIO
from uuid import uuid4

from fastapi.testclient import TestClient
from PIL import Image

from app import main
from app.store import ArtifactStore


def test_vectorize_and_fetch_artifacts(tmp_path, monkeypatch, flat_art_png):
    monkeypatch.setattr(main, "store", ArtifactStore(tmp_path, 3600))
    with TestClient(main.app) as client:
        response = client.post(
            "/api/vectorize",
            files={"file": ("art.png", flat_art_png, "image/png")},
            data={"width_cm": "5.08", "height_cm": "5.08", "use_source_size": "false"},
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["width_px"] == 600
        assert payload["height_px"] == 600
        assert payload["path_count"] >= 1

        svg = client.get(payload["svg_url"])
        assert svg.status_code == 200
        assert svg.headers["content-type"].startswith("image/svg+xml")

        png = client.get(payload["png_url"])
        assert png.status_code == 200
        assert png.headers["content-type"].startswith("image/png")


def test_default_output_uses_source_size_and_cmyk_pdf(tmp_path, monkeypatch, flat_art_png):
    monkeypatch.setattr(main, "store", ArtifactStore(tmp_path, 3600))
    with TestClient(main.app) as client:
        response = client.post(
            "/api/vectorize",
            files={"file": ("art.png", flat_art_png, "image/png")},
        )
        assert response.status_code == 200
        payload = response.json()
        assert (payload["width_px"], payload["height_px"]) == (240, 180)
        assert payload["pdf_url"]

        pdf = client.get(payload["pdf_url"])
        assert pdf.status_code == 200
        assert pdf.headers["content-type"].startswith("application/pdf")
        assert b"/DeviceCMYK" in pdf.content


def test_without_cmyk_checkbox_skips_the_pdf(tmp_path, monkeypatch, flat_art_png):
    monkeypatch.setattr(main, "store", ArtifactStore(tmp_path, 3600))
    with TestClient(main.app) as client:
        response = client.post(
            "/api/vectorize",
            files={"file": ("art.png", flat_art_png, "image/png")},
            data={"include_cmyk": "false", "use_source_size": "false"},
        )
    assert response.status_code == 200
    assert response.json()["pdf_url"] is None
    assert response.json()["width_px"] == 3543

    png = client.get(response.json()["png_url"])
    assert png.status_code == 200
    assert Image.open(BytesIO(png.content)).mode == "RGBA"


def test_health_endpoint_returns_ok():
    with TestClient(main.app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_missing_file_names_field(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "store", ArtifactStore(tmp_path, 3600))
    with TestClient(main.app) as client:
        response = client.post("/api/vectorize", data={})
    assert response.status_code == 422
    assert "file" in str(response.json()["detail"])


def test_invalid_option_names_field(tmp_path, monkeypatch, flat_art_png):
    monkeypatch.setattr(main, "store", ArtifactStore(tmp_path, 3600))
    with TestClient(main.app) as client:
        response = client.post(
            "/api/vectorize",
            files={"file": ("art.png", flat_art_png, "image/png")},
            data={"tolerance": "999"},
        )
    assert response.status_code == 422
    assert "tolerance" in response.json()["detail"]


def test_invalid_include_cmyk_names_field(tmp_path, monkeypatch, flat_art_png):
    monkeypatch.setattr(main, "store", ArtifactStore(tmp_path, 3600))
    with TestClient(main.app) as client:
        response = client.post(
            "/api/vectorize",
            files={"file": ("art.png", flat_art_png, "image/png")},
            data={"include_cmyk": "maybe"},
        )
    assert response.status_code == 422
    assert "include_cmyk" in str(response.json()["detail"])


def test_unknown_artifact_returns_404(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "store", ArtifactStore(tmp_path, 3600))
    with TestClient(main.app) as client:
        response = client.get(f"/outputs/{uuid4()}/artwork.png")
    assert response.status_code == 404


def test_expired_artifact_returns_404(tmp_path, monkeypatch, flat_art_png):
    monkeypatch.setattr(main, "store", ArtifactStore(tmp_path, ttl_seconds=0))
    with TestClient(main.app) as client:
        response = client.post(
            "/api/vectorize",
            files={"file": ("art.png", flat_art_png, "image/png")},
            data={"width_cm": "5.08", "height_cm": "5.08"},
        )
        payload = response.json()
        assert client.get(payload["png_url"]).status_code == 404
        assert client.get(payload["svg_url"]).status_code == 404


def test_startup_cleanup_removes_stale_artifacts(tmp_path, monkeypatch):
    stale_store = ArtifactStore(tmp_path, ttl_seconds=0)
    stale_id = stale_store.create_job()
    stale_store.write(stale_id, "artwork.png", b"data")
    monkeypatch.setattr(main, "store", stale_store)
    with TestClient(main.app):
        pass
    assert not stale_store.job_dir(stale_id).exists()
