import logging

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.integrations.llm.base import LLMRateLimitError
from app.integrations.llm.factory import get_llm_provider
from app.modules.upload.service import save_upload
from app.modules.upload.validators import UploadValidationError
from app.services.bill_processing_service import get_status, load_bill, process_bill
from app.services.csv_sync_service import sync_bill_to_csv

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/bills", tags=["bills"])

_bill_images: dict[str, str] = {}


class ProcessRequest(BaseModel):
    extraction_mode: str | None = None
    llm_provider: str | None = None


@router.post("/upload")
async def upload_bill(file: UploadFile = File(...)):
    content = await file.read()
    try:
        bill_id, saved_path = save_upload(file.filename, content)
    except UploadValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    _bill_images[bill_id] = str(saved_path)
    return {"bill_id": bill_id, "status": "uploaded"}


@router.post("/{bill_id}/process")
def process(bill_id: str, body: ProcessRequest = ProcessRequest()):
    image_path = _bill_images.get(bill_id)
    if image_path is None:
        raise HTTPException(status_code=404, detail=f"Unknown bill_id '{bill_id}'. Upload it first.")

    from pathlib import Path

    try:
        bill = process_bill(bill_id, Path(image_path), extraction_mode=body.extraction_mode, llm_provider_name=body.llm_provider)
    except LLMRateLimitError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - surface a clear error to the UI instead of a raw 500 traceback
        raise HTTPException(status_code=502, detail=f"Processing failed: {exc}") from exc

    # Keep output/level1.csv and level2.csv in sync with this upload. Best-effort: if it hits a
    # rate limit, the bill was already extracted successfully, so don't fail the whole response -
    # just tell the UI the CSVs weren't updated for this bill yet.
    csv_synced = True
    try:
        provider = get_llm_provider(body.llm_provider)
        sync_bill_to_csv(provider, bill_id, bill)
    except LLMRateLimitError as exc:
        logger.warning("CSV sync rate-limited for bill '%s': %s", bill_id, exc)
        csv_synced = False

    return {"bill_id": bill_id, "status": "validated", "bill": bill.model_dump(), "csv_synced": csv_synced}


@router.get("/{bill_id}")
def get_bill(bill_id: str):
    bill = load_bill(bill_id)
    if bill is None:
        status = get_status(bill_id)
        raise HTTPException(status_code=404, detail=f"No extracted bill for '{bill_id}' (status: {status['status']})")
    return bill.model_dump()


@router.get("/{bill_id}/image")
def get_bill_image(bill_id: str):
    image_path = _bill_images.get(bill_id)
    if image_path is None:
        raise HTTPException(status_code=404, detail=f"Unknown bill_id '{bill_id}'")
    return FileResponse(image_path)
