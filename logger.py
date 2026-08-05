"""
Centralized logging configuration for the Financial News Intelligence System.

This module provides a single application-wide logger using Loguru.
Logs are written both to the terminal and to a rotating log file.
"""

import sys
from pathlib import Path

from loguru import logger


# ------------------------------------------------------------
# Logging Configuration
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "scraper.log"


def setup_logger() -> None:
    """
    Configure the application-wide logging system.

    The logger writes messages to both:
        1. The terminal.
        2. A rotating log file.

    Existing Loguru handlers are removed first to prevent duplicate
    log messages if this function is called more than once.
    """

    # Ensure the log directory exists.
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    # Remove Loguru's default handler.
    logger.remove()

    # Add terminal logging.
    logger.add(
        sys.stdout,
        level="INFO",
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<level>{message}</level>"
        ),
        colorize=True,
    )

    # Add rotating file logging.
    logger.add(
        LOG_FILE,
        level="DEBUG",
        rotation="10 MB",
        retention="7 days",
        compression="zip",
        encoding="utf-8",
        format=(
            "{time:YYYY-MM-DD HH:mm:ss} | "
            "{level: <8} | "
            "{name}:{function}:{line} | "
            "{message}"
        ),
    )


def get_logger():
    """
    Return the configured Loguru logger instance.

    Returns:
        The global Loguru logger.
    """

    return logger