"""
ScanX financial news scraper.

Fetches recent financial news from ScanX and converts
source-specific HTML into normalized NewsArticle objects.
"""

import json
from datetime import datetime, timezone, timedelta
from typing import Any, Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from loguru import logger
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from scrapers.article_parser import ArticleParser
from scrapers.base_scraper import BaseScraper, NewsArticle
from utils import normalize_url


class ScanXScraper(BaseScraper):
    """Scraper implementation for ScanX financial news."""

    source_name = "ScanX"

    BASE_URL = "https://scanx.trade/stock-market-news"

    ARTICLE_SECTIONS = (
        "/stock-market-news/companies/",
        "/stock-market-news/markets/",
        "/stock-market-news/global/",
        "/stock-market-news/ipo/",
        "/stock-market-news/equity-markets/",
        "/stock-market-news/orders-deals/",
        "/stock-market-news/portfolio-news/",
    )

    EXCLUDED_PATHS = {
        "/stock-market-news",
        "/stock-market-news/stocks",
        "/stock-market-news/corporate-actions",
        "/stock-market-news/earnings",
        "/stock-market-news/latest-news",
        "/stock-market-news/news-feeds",
        "/stock-market-news/connect-the-dots",
        "/stock-market-news/markets",
        "/stock-market-news/global",
        "/stock-market-news/ipo",
        "/stock-market-news/equity-markets",
        "/stock-market-news/companies",
        "/stock-market-news/orders-deals",
        "/stock-market-news/portfolio-news",
    }

    def __init__(
        self,
        timeout: int = 20,
        max_articles: int = 10,
    ) -> None:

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
                "Accept-Language": "en-IN,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Cache-Control": "no-cache",
                "Pragma": "no-cache",
                "DNT": "1",
                "Upgrade-Insecure-Requests": "1",
                "Connection": "keep-alive",
            }
        )

        self.parser = ArticleParser(
            source_name=self.source_name,
        )

    @staticmethod
    def _get_user_agent() -> str:
        """Return a browser-like User-Agent."""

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
        """Perform HTTP GET with retry handling."""

        response = self.session.get(
            url,
            timeout=self.timeout,
            allow_redirects=True,
        )

        response.raise_for_status()

        return response

    def fetch_latest(self) -> list[NewsArticle]:
        """Fetch recent ScanX articles."""

        logger.info(
            "Starting ScanX scraper: {}",
            self.BASE_URL,
        )

        try:
            response = self._get(self.BASE_URL)

        except requests.RequestException as exc:
            logger.error(
                "ScanX listing request failed: {}",
                exc,
            )
            return []

        soup = BeautifulSoup(
            response.text,
            "lxml",
        )

        article_urls = self._extract_article_urls(
            soup,
            self.BASE_URL,
        )

        logger.info(
            "ScanX candidate article URLs found: {}",
            len(article_urls),
        )

        articles: list[NewsArticle] = []

        for article_url in article_urls[: self.max_articles]:

            article = self.parse_article(
                article_url,
            )

            if article is not None:
                articles.append(article)

        logger.info(
            "ScanX scraper completed: {} articles parsed",
            len(articles),
        )

        return articles

    def parse_article(
        self,
        url: str,
    ) -> Optional[NewsArticle]:
        """Download and parse one ScanX article."""

        normalized_url = normalize_url(url)

        if not normalized_url:
            return None

        try:
            response = self._get(
                normalized_url,
            )

        except requests.RequestException as exc:
            logger.warning(
                "ScanX article request failed: {} | {}",
                normalized_url,
                exc,
            )
            return None

        article = self.parser.parse(
            html=response.text,
            url=normalized_url,
        )

        if article is None:
            return None

        metadata = self._extract_jsonld_metadata(
            response.text,
        )

        self._apply_metadata(
            article,
            metadata,
        )

        if not self._validate_article(article):
            return None

        return article

    @classmethod
    def _extract_article_urls(
        cls,
        soup: BeautifulSoup,
        base_url: str,
    ) -> list[str]:
        """Extract actual ScanX article URLs."""

        urls: list[str] = []
        seen: set[str] = set()

        for anchor in soup.find_all(
            "a",
            href=True,
        ):

            href = anchor.get("href")

            if not href:
                continue

            absolute_url = urljoin(
                base_url,
                href,
            )

            normalized_url = normalize_url(
                absolute_url,
            )

            if not normalized_url:
                continue

            lower_url = normalized_url.lower()

            if "scanx.trade" not in lower_url:
                continue

            if "/stock-market-news/" not in lower_url:
                continue

            clean_url = lower_url.rstrip("/")

            if clean_url in cls.EXCLUDED_PATHS:
                continue

            if not any(
                section in lower_url
                for section in cls.ARTICLE_SECTIONS
            ):
                continue

            last_part = clean_url.rsplit(
                "/",
                1,
            )[-1]

            if not last_part.isdigit():
                continue

            if normalized_url in seen:
                continue

            seen.add(normalized_url)
            urls.append(normalized_url)

        return urls

    @staticmethod
    def _extract_jsonld_metadata(
        html: str,
    ) -> dict[str, Any]:
        """Extract NewsArticle metadata from ScanX JSON-LD."""

        soup = BeautifulSoup(
            html,
            "lxml",
        )

        scripts = soup.find_all(
            "script",
            type="application/ld+json",
        )

        for script in scripts:

            raw = (
                script.string
                or script.get_text(strip=True)
            )

            if not raw:
                continue

            try:
                data = json.loads(raw)

            except (
                json.JSONDecodeError,
                TypeError,
            ):
                continue

            candidates: list[dict[str, Any]] = []

            if isinstance(data, dict):

                candidates.append(data)

                graph = data.get("@graph")

                if isinstance(graph, list):
                    candidates.extend(
                        item
                        for item in graph
                        if isinstance(item, dict)
                    )

            elif isinstance(data, list):

                candidates.extend(
                    item
                    for item in data
                    if isinstance(item, dict)
                )

            for item in candidates:

                article_type = item.get("@type")

                if isinstance(article_type, list):

                    valid_type = (
                        "NewsArticle" in article_type
                        or "Article" in article_type
                    )

                else:

                    valid_type = article_type in {
                        "NewsArticle",
                        "Article",
                    }

                if valid_type:
                    return item

        return {}

    @classmethod
    def _apply_metadata(
        cls,
        article: NewsArticle,
        metadata: dict[str, Any],
    ) -> None:
        """Apply ScanX JSON-LD metadata."""

        if not metadata:
            return

        headline = metadata.get(
            "headline",
        )

        if (
            isinstance(headline, str)
            and headline.strip()
            and not getattr(
                article,
                "title",
                None,
            )
        ):
            article.title = headline.strip()

        published = metadata.get(
            "datePublished",
        )

        if (
            isinstance(published, str)
            and published.strip()
        ):

            current_published = getattr(
                article,
                "published",
                None,
            )

            if not current_published:
                article.published = (
                    cls._to_ist(published)
                )

        author = metadata.get(
            "author",
        )

        author_name = cls._extract_author_name(
            author,
        )

        if author_name:

            current_author = getattr(
                article,
                "author",
                None,
            )

            if (
                not current_author
                or current_author.strip().lower()
                == "dhan"
            ):
                article.author = author_name

        article_body = metadata.get(
            "articleBody",
        )

        if (
            isinstance(article_body, str)
            and len(article_body.strip()) > 200
        ):

            current_content = getattr(
                article,
                "content",
                None,
            )

            if (
                not current_content
                or len(current_content.strip()) < 200
            ):
                article.content = (
                    article_body.strip()
                )

    @staticmethod
    def _extract_author_name(
        author: Any,
    ) -> Optional[str]:
        """Normalize JSON-LD author data."""

        if isinstance(author, str):

            value = author.strip()

            return value or None

        if isinstance(author, dict):

            name = author.get("name")

            if isinstance(name, str):

                value = name.strip()

                return value or None

        if isinstance(author, list):

            names: list[str] = []

            for item in author:

                name = (
                    ScanXScraper
                    ._extract_author_name(item)
                )

                if name:
                    names.append(name)

            if names:
                return ", ".join(
                    dict.fromkeys(names)
                )

        return None

    @staticmethod
    def _to_ist(
        value: str,
    ) -> str:
        """Convert ISO timestamp to India Standard Time."""

        try:

            normalized = value.strip()

            if normalized.endswith("Z"):
                normalized = (
                    normalized[:-1]
                    + "+00:00"
                )

            dt = datetime.fromisoformat(
                normalized,
            )

            if dt.tzinfo is None:
                dt = dt.replace(
                    tzinfo=timezone.utc,
                )

            ist = dt.astimezone(
                timezone(
                    timedelta(
                        hours=5,
                        minutes=30,
                    )
                )
            )

            return ist.isoformat()

        except (
            ValueError,
            TypeError,
        ):
            return value