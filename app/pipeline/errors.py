"""Validation errors raised by the image pipeline."""


class InvalidUploadError(ValueError):
    """An uploaded image violates an input constraint."""

    def __init__(self, field: str, message: str) -> None:
        self.field = field
        self.message = message
        super().__init__(f"{field}: {message}")
