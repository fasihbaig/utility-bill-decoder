from app.config.settings import get_settings
from app.modules.ocr.base import OCREngine


def get_ocr_engine() -> OCREngine:
    settings = get_settings()
    if settings.ocr_engine == "tesseract":
        from app.modules.ocr.tesseract_engine import TesseractEngine

        return TesseractEngine(tesseract_cmd=settings.tesseract_cmd)
    if settings.ocr_engine == "paddleocr":
        from app.modules.ocr.tesseract_engine import PaddleOCREngine

        return PaddleOCREngine()
    raise ValueError(f"Unknown OCR_ENGINE: {settings.ocr_engine!r} (expected 'tesseract' or 'paddleocr')")
