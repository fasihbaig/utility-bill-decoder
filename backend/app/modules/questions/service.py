import json
import logging

from app.integrations.llm.base import LLMProvider
from app.modules.extraction.schemas import BillExtraction
from app.modules.questions.calculator import QUESTION_CALCULATORS
from app.modules.questions.prompts import (
    ANSWER_SYSTEM_PROMPT,
    ANSWER_USER_PROMPT_TEMPLATE,
    FREEFORM_SYSTEM_PROMPT,
    FREEFORM_USER_PROMPT_TEMPLATE,
    UNAVAILABLE_NOTE,
)

logger = logging.getLogger(__name__)


def answer_fixed_question(provider: LLMProvider, bill: BillExtraction, question_id: int, question_text: str) -> str:
    """question_id is the 1-12 index from level2.csv, driving which deterministic calculator runs."""
    calculator = QUESTION_CALCULATORS.get(question_id)
    if calculator is None:
        return answer_freeform_question(provider, bill, question_text)

    facts = calculator(bill)
    if not facts.get("available"):
        facts_text = json.dumps(facts) + "\n" + UNAVAILABLE_NOTE
    else:
        facts_text = json.dumps(facts, default=str)

    prompt = ANSWER_USER_PROMPT_TEMPLATE.format(question=question_text, facts=facts_text)
    logger.info("Sending prompt to LLM (fixed question %s)", question_id)
    answer = provider.complete_text(system_prompt=ANSWER_SYSTEM_PROMPT, user_prompt=prompt).strip()
    logger.info("Response received from LLM (%d chars)", len(answer))
    return answer


def answer_freeform_question(provider: LLMProvider, bill: BillExtraction, question_text: str) -> str:
    """Used for arbitrary user-typed questions in the app UI."""
    bill_json = json.dumps(bill.model_dump(), default=str, indent=2)
    prompt = FREEFORM_USER_PROMPT_TEMPLATE.format(bill_json=bill_json, question=question_text)
    logger.info("Sending prompt to LLM (freeform question)")
    answer = provider.complete_text(system_prompt=FREEFORM_SYSTEM_PROMPT, user_prompt=prompt).strip()
    logger.info("Response received from LLM (%d chars)", len(answer))
    return answer
