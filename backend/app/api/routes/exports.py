import csv
import json
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.config.settings import get_settings
from app.integrations.llm.base import LLMRateLimitError

router = APIRouter(prefix="/api/exports", tags=["exports"])


class GenerateRequest(BaseModel):
    bills_dir: str
    level1_template: str
    level2_template: str
    extraction_mode: str | None = None
    llm_provider: str | None = None


@router.post("/generate")
def generate_exports(body: GenerateRequest):
    """Runs the same batch pipeline as scripts/generate_results.py (in-process) over
    the given folder, so the app's "generate results" action and the CLI stay identical."""
    import sys

    backend_dir = Path(__file__).resolve().parent.parent.parent.parent
    sys.path.insert(0, str(backend_dir))

    from scripts.generate_results import _find_bill_image, _read_level1_template, _read_level2_template

    from app.integrations.llm.factory import get_llm_provider
    from app.modules.export.csv_generator import write_level1_csv, write_level2_csv
    from app.modules.questions.service import answer_fixed_question
    from app.services.bill_processing_service import process_bill

    settings = get_settings()
    bills_dir, output_dir = Path(body.bills_dir), Path(settings.output_dir)

    try:
        bill_ids = _read_level1_template(Path(body.level1_template))
        question_rows = _read_level2_template(Path(body.level2_template))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=f"Template not found: {exc}") from exc

    provider = get_llm_provider(body.llm_provider)
    bills_by_id, level1_rows = {}, []

    for bill_id in bill_ids:
        try:
            image_path = _find_bill_image(bills_dir, bill_id)
            bill = process_bill(bill_id, image_path, extraction_mode=body.extraction_mode, llm_provider_name=body.llm_provider)
        except LLMRateLimitError as exc:
            raise HTTPException(status_code=429, detail=str(exc)) from exc
        except Exception as exc:  # noqa: BLE001 - keep going, but surface which bill failed
            raise HTTPException(status_code=502, detail=f"Failed to process '{bill_id}': {exc}") from exc
        bills_by_id[bill_id] = bill
        level1_rows.append((bill_id, bill))

    level2_rows = []
    for bill_id, question_id, question_text in question_rows:
        bill = bills_by_id[bill_id]
        try:
            answer = answer_fixed_question(provider, bill, int(question_id.lstrip("Qq")), question_text)
        except LLMRateLimitError as exc:
            raise HTTPException(status_code=429, detail=str(exc)) from exc
        level2_rows.append((bill_id, question_id, question_text, answer))

    write_level1_csv(output_dir / "level1.csv", level1_rows)
    write_level2_csv(output_dir / "level2.csv", level2_rows)

    return {
        "level1_rows": len(level1_rows),
        "level2_rows": len(level2_rows),
        "output_dir": str(output_dir),
    }


@router.get("/level1/rows")
def get_level1_rows():
    """Parsed rows of output/level1.csv, for the results UI (not for CSV generation)."""
    settings = get_settings()
    path = Path(settings.output_dir) / "level1.csv"
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return [{"bill_id": row["bill_id"], "data": json.loads(row["json"])} for row in csv.DictReader(f)]


@router.get("/level2/rows")
def get_level2_rows():
    """Parsed rows of output/level2.csv, for the results UI (not for CSV generation)."""
    settings = get_settings()
    path = Path(settings.output_dir) / "level2.csv"
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@router.get("/{filename}")
def download_export(filename: str):
    settings = get_settings()
    path = Path(settings.output_dir) / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"No such export file '{filename}'")
    return FileResponse(path)
