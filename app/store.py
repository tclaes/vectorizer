"""Temporary storage for generated artifacts."""

from __future__ import annotations

import shutil
import time
import uuid
from pathlib import Path

ARTIFACT_NAMES = frozenset({"artwork.png", "artwork.svg", "artwork.pdf"})


class ArtifactStore:
    """Store output files in isolated directories with a time-to-live."""

    def __init__(self, root: Path, ttl_seconds: int = 3600) -> None:
        self.root = root
        self.ttl_seconds = ttl_seconds
        self.root.mkdir(parents=True, exist_ok=True)

    def job_dir(self, job_id: str) -> Path:
        return self.root / job_id

    def create_job(self) -> str:
        job_id = str(uuid.uuid4())
        self.job_dir(job_id).mkdir()
        return job_id

    def write(self, job_id: str, filename: str, data: bytes) -> str:
        if filename not in ARTIFACT_NAMES:
            raise ValueError(f"Unexpected artifact name: {filename}")
        (self.job_dir(job_id) / filename).write_bytes(data)
        return f"/outputs/{job_id}/{filename}"

    def is_valid_id(self, job_id: str) -> bool:
        try:
            uuid.UUID(job_id)
        except ValueError:
            return False
        return True

    def is_expired(self, job_id: str) -> bool:
        path = self.job_dir(job_id)
        if not path.is_dir():
            return True
        return time.time() - path.stat().st_mtime > self.ttl_seconds

    def remove(self, job_id: str) -> None:
        shutil.rmtree(self.job_dir(job_id), ignore_errors=True)

    def cleanup_expired(self) -> None:
        now = time.time()
        for directory in self.root.iterdir():
            if directory.is_dir() and now - directory.stat().st_mtime > self.ttl_seconds:
                shutil.rmtree(directory, ignore_errors=True)
