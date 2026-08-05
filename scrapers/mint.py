"""
Mint financial news scraper.

This module fetches recent financial news from Mint and converts the
source-specific HTML into normalized NewsArticle objects.
"""

from typing import Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from scrapers.article_parser import ArticleParser
from scrapers.base_scraper import BaseScraper, NewsArticle
from utils import normalize_url


class MintScraper(BaseScraper):
    """
    Scraper implementation for Mint financial news.
    """

    source_name = "Mint"

    # Mint's business/market news page.
    BASE_URL = "https://www.livemint.com/market"

    def __init__(
        self,
        timeout: int = 20,
        max_articles: int = 10,
    ) -> None:
        """
        Initialize the Mint scraper.

        Args:
            timeout: HTTP request timeout in seconds.
            max_articles: Maximum number of articles to collect.
        """

        super().__init__(
            timeout=timeout,
            max_articles=max_articles,
        )

        self.session = requests.Session()

        self.session.headers.update(
            {
                "User-Agent": self._get_user_agent(),
                "Accept": (
                    "text/html,application/xhtml+xml,"
                    "application/xml;q=0.9,image/avif,"
                    "image/webp,*/*;q=0.8"
                ),
                "Accept-Language": "en-US,en;q=0.9",
                "Connection": "keep-alive",
            }
        )

        self.parser = ArticleParser(
            source_name=self.source_name,
        )

    @staticmethod
    def _get_user_agent() -> str:
        """
        Generate a browser-like User-Agent.

        Returns:
            User-Agent string.
        """

        try:
            return UserAgent().random
        except Exception:
            return (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/150.0.0.0 Safari/537.36"
            )

    @retry(
        retry=retry_if_exception_type(
            (
                requests.Timeout,
                requests.ConnectionError,
            )
        ),
        wait=wait_exponential(
            multiplier=1,
            min=2,
            max=10,
        ),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    def _get(self, url: str) -> requests.Response:
        """
        Perform an HTTP GET request with retry handling.

        Args:
            url: URL to request.

        Returns:
            HTTP response object.

        Raises:
            requests.RequestException: If the request fails.
        """

        response = self.session.get(
            url,
            timeout=self.timeout,
        )

        response.raise_for_status()

        return response

    def fetch_latest(self) -> list[NewsArticle]:
        """
        Fetch recent Mint articles.

        Returns:
            List of normalized NewsArticle objects.
        """

        try:
            response = self._get(self.BASE_URL)
        except requests.RequestException:
            return []

        soup = BeautifulSoup(
            response.text,
            "lxml",
        )

        article_urls = self._extract_article_urls(
            soup,
            self.BASE_URL,
        )

        articles: list[NewsArticle] = []

        for article_url in article_urls[: self.max_articles]:
            article = self.parse_article(article_url)

            if article is not None:
                articles.append(article)

        return articles

    def parse_article(
        self,
        url: str,
    ) -> Optional[NewsArticle]:
        """
        Download and parse one Mint article.

        Args:
            url: Article URL.

        Returns:
            Parsed NewsArticle or None.
        """

        normalized_url = normalize_url(url)

        try:
            response = self._get(normalized_url)
        except requests.RequestException:
            return None

        article = self.parser.parse(
            html=response.text,
            url=normalized_url,
        )

        if article is None:
            return None

        if not self._validate_article(article):
            return None

        return article

    @staticmethod
    def _extract_article_urls(
        soup: BeautifulSoup,
        base_url: str,
    ) -> list[str]:
        """
        Extract candidate article URLs from a Mint listing page.

        Args:
            soup: Parsed listing page.
            base_url: Base URL used to resolve relative URLs.

        Returns:
            Deduplicated article URLs.
        """

        urls: list[str] = []
        seen: set[str] = set()

        for anchor in soup.find_all("a", href=True):
            href = anchor.get("href")

            if not href:
                continue

            absolute_url = urljoin(
                base_url,
                href,
            )

            normalized_url = normalize_url(
                absolute_url
            )

            if not normalized_url:
                continue

            if "livemint.com" not in normalized_url:
                continue

            lower_url = normalized_url.lower()

            # Real Mint articles normally use .html URLs.
            # This prevents section/home/statistics pages
            # from being treated as articles.
            if not lower_url.endswith(".html"):
                continue

            excluded_patterns = (
                "/search",
                "/subscription",
                "/premium",
                "/about",
                "/privacy",
                "/terms",
                "/market/market-stats",
            )

            if any(
                pattern in lower_url
                for pattern in excluded_patterns
            ):
                continue

            if normalized_url in seen:
                continue

            seen.add(normalized_url)
            urls.append(normalized_url)

        return urls