from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(BACKEND_DIR / ".env"), extra="ignore")

    llm_provider: str = "anthropic"

    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-5"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    extraction_mode: str = "vision"
    ocr_engine: str = "tesseract"
    tesseract_cmd: str = ""

    # test/ is two levels above backend/ (one above code/), not one; output/ is code/output/,
    # one level above backend/.
    default_bills_dir: str = "../../test/bills"
    output_dir: str = "../output"

    data_dir: Path = BACKEND_DIR / "data"

    @property
    def uploads_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    return settings
