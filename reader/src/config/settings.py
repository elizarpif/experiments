import logging
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parents[2]
_INSECURE_DEFAULT_SECRET = "custom-super-secure-jwt-secret-key-change-it"
logger = logging.getLogger("uvicorn.error")


@dataclass(frozen=True)
class Settings:
    secret_key: str
    jwt_algorithm: str = "HS256"
    access_token_expire_days: int = 90
    telegram_bot_token: str | None = None
    db_path: str = str(APP_DIR / "lexical_hub.db")
    static_dir: Path = APP_DIR / "static"
    data_dir: str = str(APP_DIR)
    gemini_model: str = "gemini-3.5-flash-lite"


def load_settings() -> Settings:
    load_dotenv()
    load_dotenv(APP_DIR.parent / ".env")
    secret = os.getenv("SECRET_KEY")
    if not secret:
        logger.warning("SECRET_KEY не задан — используется небезопасный ключ по умолчанию!")
        secret = _INSECURE_DEFAULT_SECRET
    return Settings(
        secret_key=secret,
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN") or None,
        db_path=os.getenv("DB_PATH", str(APP_DIR / "lexical_hub.db")),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
    )
