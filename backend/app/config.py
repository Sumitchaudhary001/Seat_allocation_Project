"""Runtime configuration loaded from environment."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings:
    def __init__(self) -> None:
        db_url = os.getenv("DATABASE_URL", "").strip()
        if not db_url:
            # default: SQLite file at backend/ethara.db
            sqlite_path = BASE_DIR / "ethara.db"
            db_url = f"sqlite:///{sqlite_path.as_posix()}"
        self.database_url: str = db_url
        self.cors_origins: list[str] = [
            o.strip()
            for o in os.getenv(
                "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
            ).split(",")
            if o.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
