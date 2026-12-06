import json

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config.settings import get_settings
from app.integrations.llm.base import LLMRateLimitError
from app.integrations.llm.factory import get_llm_provider
from app.modules.questions.service import answer_freeform_question
from app.services.bill_processing_service import load_bill

router = APIRouter(prefix="/api/bills", tags=["questions"])


class QuestionRequest(BaseModel):
    question: str
    llm_provider: str | None = None


def _questions_path(bill_id: str):
    settings = get_settings()
    return settings.processed_dir / bill_id / "questions.json"


@router.post("/{bill_id}/questions")
def ask_question(bill_id: str, body: QuestionRequest):
    bill = load_bill(bill_id)
    if bill is None:
        raise HTTPException(status_code=404, detail=f"No extracted bill for '{bill_id}'. Process it first.")

    provider = get_llm_provider(body.llm_provider)
    try:
        answer = answer_freeform_question(provider, bill, body.question)
    except LLMRateLimitError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 - surface a clear error to the UI instead of a raw 500 traceback
        raise HTTPException(status_code=502, detail=f"Question answering failed: {exc}") from exc

    path = _questions_path(bill_id)
    history = json.loads(path.read_text()) if path.exists() else []
    history.append({"question": body.question, "answer": answer})
    path.write_text(json.dumps(history, indent=2))

    return {"question": body.question, "answer": answer}


@router.get("/{bill_id}/questions")
def get_question_history(bill_id: str):
    path = _questions_path(bill_id)
    if not path.exists():
        return []
    return json.loads(path.read_text())
