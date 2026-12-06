import logging

from app.integrations.llm.base import LLMProvider
from app.modules.extraction.json_utils import parse_json_response
from app.modules.extraction.prompts import EXTRACTION_SYSTEM_PROMPT, EXTRACTION_USER_PROMPT

logger = logging.getLogger(__name__)


def extract_via_vision(provider: LLMProvider, image_bytes: bytes, media_type: str) -> dict:
    logger.info("Sending prompt to LLM (vision mode, %d byte image)", len(image_bytes))
    raw = provider.complete_with_image(
        system_prompt=EXTRACTION_SYSTEM_PROMPT,
        user_prompt=EXTRACTION_USER_PROMPT,
        image_bytes=image_bytes,
        media_type=media_type,
    )
    logger.info("Response received from LLM (%d chars)", len(raw))
    return parse_json_response(raw)
