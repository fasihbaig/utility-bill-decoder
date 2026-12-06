import numpy as np
import pytesseract
from PIL import Image

from app.modules.ocr.base import OCREngine


class TesseractEngine(OCREngine):
    def __init__(self, tesseract_cmd: str = ""):
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    def extract_text(self, image_bytes: bytes) -> str:
        import io

        image = Image.open(io.BytesIO(image_bytes))
        # eng+urd so partially-Urdu bills still get a usable OCR pass; falls back to eng-only
        # if the urd language pack isn't installed on the machine running this.
        try:
            return pytesseract.image_to_string(image, lang="eng+urd")
        except pytesseract.TesseractError:
            return pytesseract.image_to_string(image, lang="eng")


class PaddleOCREngine(OCREngine):
    """Alternate OCR engine, selected via OCR_ENGINE=paddleocr. Not a dependency of the
    base requirements.txt (heavy install) - install paddleocr/paddlepaddle to use it."""

    def __init__(self):
        from paddleocr import PaddleOCR

        self._ocr = PaddleOCR(use_angle_cls=True, lang="en")

    def extract_text(self, image_bytes: bytes) -> str:
        array = np.frombuffer(image_bytes, dtype=np.uint8)
        import cv2

        image = cv2.imdecode(array, cv2.IMREAD_COLOR)
        result = self._ocr.ocr(image, cls=True)
        lines = [line[1][0] for block in result for line in block]
        return "\n".join(lines)
