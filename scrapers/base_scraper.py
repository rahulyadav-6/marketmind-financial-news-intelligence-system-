"""
Base scraper architecture for the Financial News Intelligence System.

This module defines the common data model and abstract scraper interface
used by all financial news sources.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass(slots=True)
class NewsArticle:
    """
    Represent a normalized financial news article.

    All website-specific scrapers must convert their extracted data into
    this common structure.

    Attributes:
        title: Article headline.
        url: Canonical article URL.
        published: Publication timestamp if available.
        author: Article author if available.
        category: Original category provided by the source if available.
        content: Cleaned full article text.
        source: Name of the news website.
        image_url: Article image URL if available.
    """

    title: str
    url: str
    published: Optional[str]
    author: Optional[str]
    category: Optional[str]
    content: str
    source: str
    image_url: Optional[str] = None

    # Optional metadata that can be populated during processing.
    summary: Optional[str] = None
    detected_category: Optional[str] = None
    stocks: list[str] = field(default_factory=list)
    article_hash: Optional[str] = None


class BaseScraper(ABC):
    """
    Abstract base class for all financial news scrapers.

    Each website scraper must implement the methods defined here.
    """

    source_name: str = "Unknown"

    def __init__(
        self,
        timeout: int = 20,
        max_articles: int = 10,
    ) -> None:
        """
        Initialize the base scraper.

        Args:
            timeout: HTTP request timeout in seconds.
            max_articles: Maximum number of articles to process.
        """

        self.timeout = timeout
        self.max_articles = max_articles

    @abstractmethod
    def fetch_latest(self) -> list[NewsArticle]:
        """
        Fetch the latest available articles from the source.

        Returns:
            List of normalized NewsArticle objects.

        Raises:
            NotImplementedError: If a subclass doesn't implement the method.
        """

        raise NotImplementedError

    @abstractmethod
    def parse_article(
        self,
        url: str,
    ) -> Optional[NewsArticle]:
        """
        Parse a single article page.

        Args:
            url: Article URL.

        Returns:
            NewsArticle if extraction succeeds, otherwise None.

        Raises:
            NotImplementedError: If a subclass doesn't implement the method.
        """

        raise NotImplementedError

    def _validate_article(self, article: NewsArticle) -> bool:
        """
        Validate the minimum required article fields.

        Args:
            article: Article to validate.

        Returns:
            True when the article contains sufficient information.
        """

        if not article.title.strip():
            return False

        if not article.url.strip():
            return False

        if not article.content.strip():
            return False

        if not article.source.strip():
            return False

        return True