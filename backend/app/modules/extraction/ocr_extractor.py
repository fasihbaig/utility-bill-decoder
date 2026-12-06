import logging

from app.integrations.llm.base import LLMProvider
from app.modules.extraction.json_utils import parse_json_response
from app.modules.extraction.prompts import (
    EXTRACTION_SYSTEM_PROMPT,
    EXTRACTION_USER_PROMPT,
    OCR_USER_PROMPT_PREFIX,
)
from app.modules.ocr.base import OCREngine

logger = logging.getLogger(__name__)


def extract_via_ocr(provider: LLMProvider, ocr_engine: OCREngine, image_bytes: bytes) -> tuple[dict, str]:
    logger.info("OCR started")
    ocr_text = ocr_engine.extract_text(image_bytes)
    logger.info("OCR finished (%d chars extracted)", len(ocr_text))

    prompt = OCR_USER_PROMPT_PREFIX.format(ocr_text=ocr_text) + EXTRACTION_USER_PROMPT
    logger.info("Sending prompt to LLM (OCR mode, %d chars)", len(prompt))
    raw = provider.complete_text(system_prompt=EXTRACTION_SYSTEM_PROMPT, user_prompt=prompt)
    logger.info("Response received from LLM (%d chars)", len(raw))

    return parse_json_response(raw), ocr_text
