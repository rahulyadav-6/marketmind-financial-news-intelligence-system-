"""
Shared utility functions for the Financial News Intelligence System.

This module contains reusable helpers for text cleaning, URL normalization,
content hashing, timestamps, and safe data handling.
"""

import hashlib
import re
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def clean_text(text: Optional[str]) -> str:
    """
    Clean and normalize arbitrary text.

    The function:
        - Handles None values.
        - Removes excessive whitespace.
        - Removes leading and trailing whitespace.
        - Normalizes line breaks.

    Args:
        text: Input text.

    Returns:
        Cleaned text string.
    """

    if not text:
        return ""

    # Convert multiple whitespace characters into a single space.
    cleaned = re.sub(r"\s+", " ", text)

    return cleaned.strip()


def normalize_title(title: str) -> str:
    """
    Normalize an article title for comparison and duplicate detection.

    Args:
        title: Original article title.

    Returns:
        Lowercase normalized title.
    """

    cleaned = clean_text(title).lower()

    # Remove punctuation while preserving alphanumeric characters.
    cleaned = re.sub(r"[^\w\s]", "", cleaned)

    # Normalize repeated spaces.
    cleaned = re.sub(r"\s+", " ", cleaned)

    return cleaned.strip()


def normalize_url(url: str) -> str:
    """
    Normalize a URL to improve duplicate detection.

    Tracking parameters commonly added by websites are removed.

    Args:
        url: Original article URL.

    Returns:
        Normalized URL.
    """

    if not url:
        return ""

    url = url.strip()

    parsed = urlsplit(url)

    # Parameters commonly used for analytics/tracking.
    tracking_parameters = {
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_term",
        "utm_content",
        "fbclid",
        "gclid",
        "ref",
    }

    query_parameters = [
        (key, value)
        for key, value in parse_qsl(parsed.query, keep_blank_values=True)
        if key.lower() not in tracking_parameters
    ]

    normalized_query = urlencode(query_parameters)

    normalized = urlunsplit(
        (
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path.rstrip("/"),
            normalized_query,
            "",
        )
    )

    return normalized


def normalize_article_text(text: str) -> str:
    """
    Normalize article content before hashing.

    Args:
        text: Raw article text.

    Returns:
        Normalized article text.
    """

    cleaned = clean_text(text).lower()

    # Remove non-word characters while retaining spaces.
    cleaned = re.sub(r"[^\w\s]", " ", cleaned)

    # Normalize whitespace.
    cleaned = re.sub(r"\s+", " ", cleaned)

    return cleaned.strip()


def generate_article_hash(title: str, article_text: str) -> str:
    """
    Generate a deterministic SHA-256 hash for an article.

    The hash is generated from the normalized title and article text.

    Args:
        title: Article title.
        article_text: Full article text.

    Returns:
        SHA-256 hexadecimal hash.
    """

    normalized_title = normalize_title(title)
    normalized_article = normalize_article_text(article_text)

    content = f"{normalized_title}|{normalized_article}"

    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def generate_text_hash(text: str) -> str:
    """
    Generate a SHA-256 hash from arbitrary text.

    Args:
        text: Input text.

    Returns:
        SHA-256 hexadecimal hash.
    """

    normalized = clean_text(text)

    return hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()


def utc_now_iso() -> str:
    """
    Return the current UTC timestamp in ISO-8601 format.

    Returns:
        Current UTC timestamp.
    """

    return datetime.now(timezone.utc).isoformat()


def truncate_text(text: str, max_length: int) -> str:
    """
    Truncate text safely to a maximum character length.

    Args:
        text: Input text.
        max_length: Maximum allowed length.

    Returns:
        Truncated text.
    """

    cleaned = clean_text(text)

    if len(cleaned) <= max_length:
        return cleaned

    return cleaned[: max_length - 3].rstrip() + "..."