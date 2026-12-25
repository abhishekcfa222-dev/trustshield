"""File storage: local folder (dev) or Cloud Storage (cloud)."""
from __future__ import annotations

import json
from pathlib import Path

from ..config import settings


class LocalBlobs:
    def __init__(self) -> None:
        self.root = settings.local_dir / "blobs"
        self.root.mkdir(parents=True, exist_ok=True)

    def _p(self, key: str) -> Path:
        if not key or key.startswith("/") or ".." in Path(key).parts or ".." in key.split("/"):
            raise ValueError(f"invalid blob key: {key!r}")
        p = (self.root / key.replace("/", "__")).resolve()
        if not p.is_relative_to(self.root.resolve()):
            raise ValueError(f"blob key escapes root: {key!r}")
        return p

    def put(self, key: str, data: bytes, mime: str) -> str:
        p = self._p(key)
        p.write_bytes(data)
        Path(str(p) + ".meta").write_text(json.dumps({"mime": mime}))
        return f"local://{key}"

    def get(self, key: str) -> tuple[bytes, str]:
        p = self._p(key)
        mime = json.loads(Path(str(p) + ".meta").read_text())["mime"]
        return p.read_bytes(), mime


class GcsBlobs:
    def __init__(self) -> None:
        from google.cloud import storage

        self.bucket = storage.Client(project=settings.project).bucket(settings.bucket)

    def put(self, key: str, data: bytes, mime: str) -> str:
        self.bucket.blob(key).upload_from_string(data, content_type=mime)
        return f"gs://{self.bucket.name}/{key}"

    def get(self, key: str) -> tuple[bytes, str]:
        b = self.bucket.blob(key)
        data = b.download_as_bytes()
        return data, b.content_type or "application/octet-stream"


_blobs: LocalBlobs | GcsBlobs | None = None


def blobs() -> LocalBlobs | GcsBlobs:
    global _blobs
    if _blobs is None:
        _blobs = GcsBlobs() if settings.blob_backend == "gcs" else LocalBlobs()
    return _blobs
