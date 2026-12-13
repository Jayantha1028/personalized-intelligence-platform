from typing import List, Union
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
import json

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_ROOT_DB = _ROOT_DIR / "platform.db"
_DEFAULT_DB_URL = f"sqlite+aiosqlite:///{_ROOT_DB}"
_DEFAULT_SECRET = "antigravity-intelligence-platform-jwt-signing-key-2026-v2"


class Settings(BaseSettings):
    APP_NAME: str = "Personal Intelligence & Opportunities Platform"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_STR: str = "/api"
    SECRET_KEY: str = _DEFAULT_SECRET
    
    # Database URL: anchored to workspace root SQLite for consistency across working dirs
    DATABASE_URL: str = _DEFAULT_DB_URL
    
    # CORS Origins
    CORS_ORIGINS: Union[str, List[str]] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
        "http://localhost:3002",
        "http://127.0.0.1:3002",
        "http://localhost:5000",
    ]
    
    # Optional LLM Key
    GEMINI_API_KEY: str = ""

    # Optional Notification Channels
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""
    EMAIL_NOTIFICATIONS_ENABLED: bool = False
    
    @field_validator("DATABASE_URL", mode="before")
    def resolve_sqlite_url(cls, v: str) -> str:
        if isinstance(v, str) and v.startswith("sqlite+aiosqlite:///./"):
            rel_path = v.replace("sqlite+aiosqlite:///./", "", 1)
            return f"sqlite+aiosqlite:///{_ROOT_DIR / rel_path}"
        return v

    @field_validator("CORS_ORIGINS", mode="before")
    def parse_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, str) and v.startswith("["):
            try:
                return json.loads(v)
            except Exception:
                return ["*"]
        return v

    model_config = SettingsConfigDict(
        env_file=str(_ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
