from dataclasses import dataclass, field
from pathlib import Path

from app.config.settings import get_settings
from app.integrations.llm.factory import get_llm_provider
from app.modules.extraction.ocr_extractor import extract_via_ocr
from app.modules.extraction.schemas import BillExtraction
from app.modules.extraction.vision_extractor import extract_via_vision
from app.modules.preprocessing.image_processor import preprocess_image

_MEDIA_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


@dataclass
class ExtractionResult:
    bill: BillExtraction
    raw_json: dict
    ocr_text: str | None = None
    issues: list[str] = field(default_factory=list)


def extract_bill(
    image_path: Path,
    extraction_mode: str | None = None,
    llm_provider_name: str | None = None,
) -> ExtractionResult:
    """The single entry point used by both the API and the CLI batch script."""
    settings = get_settings()
    mode = (extraction_mode or settings.extraction_mode).lower()
    media_type = _MEDIA_TYPES.get(image_path.suffix.lower())
    if media_type is None:
        raise ValueError(f"Unsupported image format: {image_path.suffix}")

    original_bytes = image_path.read_bytes()
    preprocessed_bytes = preprocess_image(original_bytes)

    provider = get_llm_provider(llm_provider_name)

    ocr_text = None
    if mode == "vision":
        raw_json = extract_via_vision(provider, preprocessed_bytes, media_type)
    elif mode == "ocr":
        from app.modules.ocr.factory import get_ocr_engine

        raw_json, ocr_text = extract_via_ocr(provider, get_ocr_engine(), original_bytes)
    else:
        raise ValueError(f"Unknown EXTRACTION_MODE: {mode!r} (expected 'vision' or 'ocr')")

    issues: list[str] = []
    try:
        bill = BillExtraction.model_validate(raw_json)
    except Exception as exc:  # noqa: BLE001 - surface validation issues, still try to salvage partial data
        issues.append(f"Schema validation failed, falling back to partial parse: {exc}")
        bill = BillExtraction.model_construct(**{k: v for k, v in raw_json.items() if k in BillExtraction.model_fields})

    return ExtractionResult(bill=bill, raw_json=raw_json, ocr_text=ocr_text, issues=issues)
