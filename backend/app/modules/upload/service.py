import re
import uuid
from pathlib import Path

from app.config.settings import get_settings
from app.modules.upload.validators import validate_upload


def save_upload(filename: str, content: bytes) -> tuple[str, Path]:
    """Validates and saves an uploaded bill. Returns (bill_id, saved_path).

    bill_id is derived from the filename (matching the batch CLI and the README's "bill_id
    is the image filename without extension" rule), so re-uploading the same bill updates
    its existing level1.csv/level2.csv row instead of adding a duplicate under a fresh
    random id.
    """
    validate_upload(filename, content)
    settings = get_settings()

    ext = Path(filename).suffix.lower()
    stem = Path(filename).stem
    bill_id = re.sub(r"[^A-Za-z0-9_-]", "_", stem) or uuid.uuid4().hex[:12]
    saved_path = settings.uploads_dir / f"{bill_id}{ext}"
    saved_path.write_bytes(content)
    return bill_id, saved_path
