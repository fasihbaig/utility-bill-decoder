_ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg"}
_MAX_SIZE_BYTES = 15 * 1024 * 1024


class UploadValidationError(ValueError):
    pass


def validate_upload(filename: str, content: bytes) -> None:
    import os

    ext = os.path.splitext(filename)[1].lower()
    if ext not in _ALLOWED_EXTENSIONS:
        raise UploadValidationError(f"Unsupported file type '{ext}'. Only PNG and JPG bills are accepted.")
    if not content:
        raise UploadValidationError("Uploaded file is empty.")
    if len(content) > _MAX_SIZE_BYTES:
        raise UploadValidationError("Uploaded file is too large (max 15MB).")
