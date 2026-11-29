"""Decode and validate uploaded artwork."""

from io import BytesIO

from PIL import Image

from app.pipeline.errors import InvalidUploadError

MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_SIDE_PX = 8000
ALLOWED_FORMATS = ("PNG", "JPEG")


def decode_upload(data: bytes) -> Image.Image:
    """Return an RGBA image, or raise InvalidUploadError for unsupported input."""
    if len(data) > MAX_FILE_BYTES:
        raise InvalidUploadError("file", "File must be 20 MB or smaller")

    try:
        with Image.open(BytesIO(data)) as source:
            image_format = source.format
            if image_format not in ALLOWED_FORMATS:
                raise InvalidUploadError("file", "Only PNG and JPEG images are supported")
            width, height = source.size
            if max(width, height) > MAX_SIDE_PX:
                raise InvalidUploadError(
                    "file", f"Image dimensions must be {MAX_SIDE_PX} px or smaller"
                )
            source.load()
            return source.convert("RGBA")
    except InvalidUploadError:
        raise
    except (OSError, ValueError) as exc:
        raise InvalidUploadError("file", "File is not a readable PNG or JPEG image") from exc
