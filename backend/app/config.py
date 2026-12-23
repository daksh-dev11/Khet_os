import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    khet_data_dir: Path
    khet_preset_dir: Path
    allowed_origins: list[str]
    database_url: str
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    khet_today: str | None


def load_settings() -> Settings:
    public_dir = Path(__file__).resolve().parents[2] / "public"
    origins = os.getenv(
        "ALLOWED_ORIGIN",
        "http://localhost:3000,http://127.0.0.1:3000",
    )
    return Settings(
        khet_data_dir=Path(os.getenv("KHET_DATA_DIR", str(public_dir / "data"))),
        khet_preset_dir=Path(os.getenv("KHET_PRESET_DIR", str(public_dir / "presets"))),
        allowed_origins=[origin.strip() for origin in origins.split(",") if origin.strip()],
        database_url=os.getenv("DATABASE_URL", ""),
        llm_base_url=os.getenv("LLM_BASE_URL", ""),
        llm_api_key=os.getenv("LLM_API_KEY", ""),
        llm_model=os.getenv("LLM_MODEL", ""),
        khet_today=os.getenv("KHET_TODAY") or None,
    )
