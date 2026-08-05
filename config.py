"""
Application configuration for the Financial News Intelligence System.

This module loads environment variables and exposes application settings
through a strongly typed configuration object.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


# ============================================================
# Project Paths
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"
MODELS_DIR = BASE_DIR / "models"

DATABASE_PATH = DATA_DIR / "news.db"


# ============================================================
# Environment Variables
# ============================================================

ENV_FILE = BASE_DIR / ".env"

# Load variables from the project's .env file.
load_dotenv(ENV_FILE)


# ============================================================
# Application Settings
# ============================================================

@dataclass(frozen=True)
class Settings:
    """
    Store application-wide configuration values.

    Attributes:
        telegram_bot_token:
            Telegram bot authentication token.

        telegram_chat_id:
            Telegram destination group/channel ID.

        scraping_interval_minutes:
            Number of minutes between scheduled scraping cycles.

        summarization_model:
            Hugging Face model used for future AI summarization.

        request_timeout_seconds:
            HTTP request timeout for external services.

        max_articles_per_source:
            Maximum number of articles processed from each source.
    """

    telegram_bot_token: str
    telegram_chat_id: str

    scraping_interval_minutes: int = 30

    summarization_model: str = "facebook/bart-large-cnn"

    request_timeout_seconds: int = 20

    max_articles_per_source: int = 10


# ============================================================
# Load Settings
# ============================================================

settings = Settings(
    telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
    telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", "").strip(),

    scraping_interval_minutes=int(
        os.getenv("SCRAPING_INTERVAL_MINUTES", "30")
    ),

    summarization_model=os.getenv(
        "SUMMARIZATION_MODEL",
        "facebook/bart-large-cnn",
    ).strip(),

    request_timeout_seconds=int(
        os.getenv("REQUEST_TIMEOUT_SECONDS", "20")
    ),

    max_articles_per_source=int(
        os.getenv("MAX_ARTICLES_PER_SOURCE", "10")
    ),
)


# ============================================================
# Directory Initialization
# ============================================================

def ensure_directories() -> None:
    """
    Create required application directories if they do not exist.

    This function ensures that data, logs, and model directories are
    available before the application starts.
    """

    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    LOGS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    MODELS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

