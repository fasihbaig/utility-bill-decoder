"""The single orchestration entry point shared by the FastAPI routes and the CLI batch
script (scripts/generate_results.py). Both must call this exact code path."""

import json
from pathlib import Path

from app.config.settings import get_settings
from app.modules.extraction.schemas import BillExtraction
from app.modules.extraction.service import extract_bill
from app.modules.validation.bill_validator import validate_bill

STATUS_UPLOADED = "uploaded"
STATUS_PROCESSING = "processing"
STATUS_EXTRACTED = "extracted"
STATUS_VALIDATED = "validated"
STATUS_FAILED = "failed"


def _bill_dir(bill_id: str) -> Path:
    settings = get_settings()
    bill_dir = settings.processed_dir / bill_id
    bill_dir.mkdir(parents=True, exist_ok=True)
    return bill_dir


def _write_status(bill_id: str, status: str, error: str | None = None) -> None:
    payload = {"status": status}
    if error:
        payload["error"] = error
    (_bill_dir(bill_id) / "status.json").write_text(json.dumps(payload, indent=2))


def get_status(bill_id: str) -> dict:
    status_path = _bill_dir(bill_id) / "status.json"
    if not status_path.exists():
        return {"status": "unknown"}
    return json.loads(status_path.read_text())


def process_bill(
    bill_id: str,
    image_path: Path,
    extraction_mode: str | None = None,
    llm_provider_name: str | None = None,
) -> BillExtraction:
    """Runs preprocessing -> extraction -> schema validation -> business validation,
    persists every intermediate artifact, and returns the validated BillExtraction."""
    bill_dir = _bill_dir(bill_id)
    _write_status(bill_id, STATUS_PROCESSING)

    try:
        result = extract_bill(image_path, extraction_mode=extraction_mode, llm_provider_name=llm_provider_name)

        if result.ocr_text is not None:
            (bill_dir / "ocr.json").write_text(json.dumps({"text": result.ocr_text}, indent=2))

        (bill_dir / "extraction.json").write_text(
            json.dumps({"raw": result.raw_json, "schema_issues": result.issues}, indent=2, default=str)
        )
        _write_status(bill_id, STATUS_EXTRACTED)

        business_issues = validate_bill(result.bill)
        (bill_dir / "validation.json").write_text(
            json.dumps({"schema_issues": result.issues, "business_issues": business_issues}, indent=2)
        )
        (bill_dir / "bill.json").write_text(json.dumps(result.bill.model_dump(), indent=2, default=str))
        _write_status(bill_id, STATUS_VALIDATED)

        return result.bill
    except Exception as exc:  # noqa: BLE001 - must always record failure status for the UI/CLI to surface
        _write_status(bill_id, STATUS_FAILED, error=str(exc))
        raise


def load_bill(bill_id: str) -> BillExtraction | None:
    bill_path = _bill_dir(bill_id) / "bill.json"
    if not bill_path.exists():
        return None
    return BillExtraction.model_validate_json(bill_path.read_text())
