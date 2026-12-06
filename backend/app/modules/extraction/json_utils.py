import json
import re

# Matches a stray unquoted "bareword_key: value," line - not valid JSON syntax anywhere in this
# schema (every real key is always double-quoted), so if normal parsing fails this is almost always
# a one-off garbled token Gemini occasionally emits right before the real, correctly-quoted key.
_BAREWORD_KEY_LINE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*\s*:\s*.*,?$')


def parse_json_response(raw_text: str) -> dict:
    """LLMs sometimes wrap JSON in markdown fences or add stray text. Strip that before parsing."""
    text = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1)
    else:
        first_brace = text.find("{")
        last_brace = text.rfind("}")
        if first_brace != -1 and last_brace != -1:
            text = text[first_brace : last_brace + 1]

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        repaired = "\n".join(
            line for line in text.splitlines() if not _BAREWORD_KEY_LINE.match(line.strip())
        )
        return json.loads(repaired)
