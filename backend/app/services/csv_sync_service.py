"""Keeps output/level1.csv and output/level2.csv in sync with every bill processed through the
single-bill upload flow (API/UI), so the user doesn't have to separately run a full batch
regeneration over all bills - which re-extracts bills that haven't changed and burns a lot more
LLM quota per run than syncing one bill at a time."""

from pathlib import Path

from app.config.settings import get_settings
from app.integrations.llm.base import LLMProvider
from app.modules.export.csv_generator import upsert_level1_row, upsert_level2_rows
from app.modules.extraction.schemas import BillExtraction
from app.modules.questions.constants import FIXED_QUESTIONS
from app.modules.questions.service import answer_fixed_question


def sync_bill_to_csv(provider: LLMProvider, bill_id: str, bill: BillExtraction) -> None:
    settings = get_settings()
    output_dir = Path(settings.output_dir)

    upsert_level1_row(output_dir / "level1.csv", bill_id, bill)

    qa_rows = [
        (question_id, question_text, answer_fixed_question(provider, bill, int(question_id.lstrip("Qq")), question_text))
        for question_id, question_text in FIXED_QUESTIONS
    ]
    upsert_level2_rows(output_dir / "level2.csv", bill_id, qa_rows)
