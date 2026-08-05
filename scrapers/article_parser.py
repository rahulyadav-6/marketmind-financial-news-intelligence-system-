"""
Reusable article extraction utilities.

This module extracts the main content and metadata from news article HTML.
It uses multiple extraction strategies so the system can tolerate changes
in website HTML structures.
"""

from typing import Optional
from urllib.parse import urljoin

import trafilatura
from bs4 import BeautifulSoup
from readability import Document

from scrapers.base_scraper import NewsArticle
from utils import clean_text, normalize_url


class ArticleParser:
    """
    Extract and normalize article content from HTML documents.
    """

    def __init__(self, source_name: str) -> None:
        """
        Initialize the article parser.

        Args:
            source_name: Name of the news website being processed.
        """

        self.source_name = source_name

    def parse(
        self,
        html: str,
        url: str,
    ) -> Optional[NewsArticle]:
        """
        Extract an article from raw HTML.

        Args:
            html: Raw HTML response body.
            url: Original article URL.

        Returns:
            NewsArticle if sufficient content is extracted,
            otherwise None.
        """

        if not html.strip():
            return None

        soup = BeautifulSoup(html, "lxml")

        title = self._extract_title(soup)
        author = self._extract_author(soup)
        published = self._extract_published_time(soup)
        image_url = self._extract_image(soup, url)

        # First attempt: Trafilatura.
        content = self._extract_with_trafilatura(html)

        # Second attempt: Readability.
        if not content:
            content = self._extract_with_readability(html)

        # Third attempt: BeautifulSoup article tags.
        if not content:
            content = self._extract_with_beautifulsoup(soup)

        if not title:
            title = self._extract_title_from_content(soup)

        if not title or not content:
            return None

        normalized_url = normalize_url(url)

        article = NewsArticle(
            title=title,
            url=normalized_url,
            published=published,
            author=author,
            category=None,
            content=content,
            source=self.source_name,
            image_url=image_url,
        )

        return article

    @staticmethod
    def _extract_title(
        soup: BeautifulSoup,
    ) -> Optional[str]:
        """
        Extract the article title from common HTML metadata.

        Args:
            soup: Parsed BeautifulSoup document.

        Returns:
            Cleaned article title or None.
        """

        selectors = [
            ("meta", {"property": "og:title"}),
            ("meta", {"name": "twitter:title"}),
        ]

        for tag_name, attributes in selectors:
            tag = soup.find(tag_name, attrs=attributes)

            if tag and tag.get("content"):
                title = clean_text(tag["content"])

                if title:
                    return title

        heading = soup.find("h1")

        if heading:
            title = clean_text(heading.get_text(" ", strip=True))

            if title:
                return title

        if soup.title:
            title = clean_text(soup.title.get_text(" ", strip=True))

            if title:
                return title

        return None

    @staticmethod
    def _extract_title_from_content(
        soup: BeautifulSoup,
    ) -> Optional[str]:
        """
        Extract a fallback title from the first meaningful heading.

        Args:
            soup: Parsed BeautifulSoup document.

        Returns:
            Cleaned title or None.
        """

        for heading in soup.find_all(["h1", "h2", "h3"]):
            text = clean_text(heading.get_text(" ", strip=True))

            if len(text) >= 10:
                return text

        return None

    @staticmethod
    def _extract_author(
        soup: BeautifulSoup,
    ) -> Optional[str]:
        """
        Extract the article author from common metadata.

        Args:
            soup: Parsed BeautifulSoup document.

        Returns:
            Author name or None.
        """

        meta_selectors = [
            {"name": "author"},
            {"property": "article:author"},
        ]

        for attributes in meta_selectors:
            tag = soup.find("meta", attrs=attributes)

            if tag and tag.get("content"):
                author = clean_text(tag["content"])

                if author:
                    return author

        author_element = soup.select_one(
            "[rel='author'], .author, .byline, [class*='author']"
        )

        if author_element:
            author = clean_text(
                author_element.get_text(" ", strip=True)
            )

            if author:
                return author

        return None

    @staticmethod
    def _extract_published_time(
        soup: BeautifulSoup,
    ) -> Optional[str]:
        """
        Extract publication time from metadata.

        Args:
            soup: Parsed BeautifulSoup document.

        Returns:
            Publication timestamp or None.
        """

        meta_selectors = [
            {"property": "article:published_time"},
            {"name": "publish-date"},
            {"name": "date"},
        ]

        for attributes in meta_selectors:
            tag = soup.find("meta", attrs=attributes)

            if tag and tag.get("content"):
                published = clean_text(tag["content"])

                if published:
                    return published

        time_element = soup.find("time")

        if time_element:
            datetime_value = time_element.get("datetime")

            if datetime_value:
                return clean_text(datetime_value)

            time_text = clean_text(
                time_element.get_text(" ", strip=True)
            )

            if time_text:
                return time_text

        return None

    @staticmethod
    def _extract_image(
        soup: BeautifulSoup,
        base_url: str,
    ) -> Optional[str]:
        """
        Extract the primary article image.

        Args:
            soup: Parsed BeautifulSoup document.
            base_url: Article URL used to resolve relative image paths.

        Returns:
            Absolute image URL or None.
        """

        og_image = soup.find(
            "meta",
            attrs={"property": "og:image"},
        )

        if og_image and og_image.get("content"):
            return urljoin(
                base_url,
                og_image["content"].strip(),
            )

        twitter_image = soup.find(
            "meta",
            attrs={"name": "twitter:image"},
        )

        if twitter_image and twitter_image.get("content"):
            return urljoin(
                base_url,
                twitter_image["content"].strip(),
            )

        image = soup.find("img")

        if image and image.get("src"):
            return urljoin(
                base_url,
                image["src"].strip(),
            )

        return None

    @staticmethod
    def _extract_with_trafilatura(
        html: str,
    ) -> Optional[str]:
        """
        Extract the primary article body using Trafilatura.

        Args:
            html: Raw HTML.

        Returns:
            Extracted article text or None.
        """

        try:
            content = trafilatura.extract(
                html,
                include_comments=False,
                include_tables=False,
                include_links=False,
                favor_precision=True,
            )
        except Exception:
            return None

        if content:
            return clean_text(content)

        return None

    @staticmethod
    def _extract_with_readability(
        html: str,
    ) -> Optional[str]:
        """
        Extract article content using readability-lxml.

        Args:
            html: Raw HTML.

        Returns:
            Extracted article text or None.
        """

        try:
            document = Document(html)
            article_html = document.summary()

            soup = BeautifulSoup(
                article_html,
                "lxml",
            )

            content = clean_text(
                soup.get_text(" ", strip=True)
            )

            if content:
                return content

        except Exception:
            return None

        return None

    @staticmethod
    def _extract_with_beautifulsoup(
        soup: BeautifulSoup,
    ) -> Optional[str]:
        """
        Extract article text from common semantic HTML containers.

        Args:
            soup: Parsed BeautifulSoup document.

        Returns:
            Extracted text or None.
        """

        article = soup.find("article")

        if article:
            content = clean_text(
                article.get_text(" ", strip=True)
            )

            if content:
                return content

        selectors = [
            "main",
            "[role='main']",
            ".article-content",
            ".article-body",
            ".story-content",
            ".story-body",
            ".content",
        ]

        for selector in selectors:
            element = soup.select_one(selector)

            if not element:
                continue

            content = clean_text(
                element.get_text(" ", strip=True)
            )

            if content:
                return content

        return None