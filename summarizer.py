
"""
Financial news summarization engine.

This module converts full financial news articles into concise,
readable summaries while keeping the implementation independent
from individual news scrapers.
"""

from __future__ import annotations

import re
from typing import Optional

from scrapers.base_scraper import NewsArticle


class Summarizer:
    """
    Generate concise summaries for financial news articles.

    The current implementation uses an extractive approach so the
    system works without downloading a large AI model. A Hugging Face
    model can be added later without changing the rest of the pipeline.
    """

    def __init__(
        self,
        max_sentences: int = 3,
        max_characters: int = 600,
    ) -> None:
        """
        Initialize the summarizer.

        Args:
            max_sentences: Maximum number of sentences in a summary.
            max_characters: Maximum summary length.
        """

        self.max_sentences = max(1, max_sentences)
        self.max_characters = max(100, max_characters)

    def summarize(
        self,
        article: NewsArticle,
    ) -> str:
        """
        Generate a summary for a NewsArticle.

        Args:
            article: Normalized financial news article.

        Returns:
            Concise article summary.
        """

        content = self._clean_text(article.content)

        if not content:
            return article.title.strip()

        sentences = self._split_sentences(content)

        if not sentences:
            return self._truncate(content)

        selected = self._select_sentences(
            sentences,
            article.title,
        )

        summary = " ".join(selected)

        return self._truncate(summary)

    def summarize_text(
        self,
        text: str,
        title: Optional[str] = None,
    ) -> str:
        """
        Summarize raw text without requiring a NewsArticle object.

        Args:
            text: Article text.
            title: Optional article title used for relevance scoring.

        Returns:
            Concise summary.
        """

        content = self._clean_text(text)

        if not content:
            return ""

        sentences = self._split_sentences(content)

        if not sentences:
            return self._truncate(content)

        selected = self._select_sentences(
            sentences,
            title or "",
        )

        return self._truncate(" ".join(selected))

    def _select_sentences(
        self,
        sentences: list[str],
        title: str,
    ) -> list[str]:
        """
        Select the most informative sentences.

        Financially relevant sentences receive additional weight.
        """

        if len(sentences) <= self.max_sentences:
            return sentences

        title_words = self._words(title)

        financial_keywords = {
            "profit",
            "loss",
            "revenue",
            "earnings",
            "sales",
            "growth",
            "decline",
            "surge",
            "fall",
            "rally",
            "shares",
            "stock",
            "market",
            "nifty",
            "sensex",
            "results",
            "quarter",
            "q1",
            "q2",
            "q3",
            "q4",
            "acquisition",
            "merger",
            "dividend",
            "order",
            "contract",
            "investment",
            "investor",
            "debt",
            "ebitda",
            "margin",
            "guidance",
            "sebi",
            "ipo",
        }

        scored: list[tuple[float, int, str]] = []

        for index, sentence in enumerate(sentences):
            words = self._words(sentence)

            if not words:
                continue

            score = 0.0

            # Prefer sentences containing title concepts.
            score += len(words & title_words) * 2.0

            # Prefer financial information.
            score += len(words & financial_keywords) * 1.5

            # Slight preference for early sentences.
            score += max(0.0, 1.0 - (index * 0.05))

            # Penalize extremely short sentences.
            if len(words) < 6:
                score -= 1.0

            scored.append(
                (
                    score,
                    index,
                    sentence,
                )
            )

        scored.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        selected = sorted(
            scored[: self.max_sentences],
            key=lambda item: item[1],
        )

        return [
            sentence
            for _, _, sentence in selected
        ]

    @staticmethod
    def _clean_text(text: str) -> str:
        """
        Normalize article text before summarization.
        """

        if not text:
            return ""

        text = re.sub(
            r"\s+",
            " ",
            text,
        )

        text = re.sub(
            r"\[[^\]]*\]",
            "",
            text,
        )

        return text.strip()

    @staticmethod
    def _split_sentences(text: str) -> list[str]:
        """
        Split article text into basic sentences.
        """

        sentences = re.split(
            r"(?<=[.!?])\s+",
            text,
        )

        return [
            sentence.strip()
            for sentence in sentences
            if len(sentence.strip()) >= 20
        ]

    @staticmethod
    def _words(text: str) -> set[str]:
        """
        Extract normalized words from text.
        """

        return set(
            re.findall(
                r"[a-zA-Z0-9]+",
                text.lower(),
            )
        )

    def _truncate(self, text: str) -> str:
        """
        Limit summary to the configured character count.
        """

        text = text.strip()

        if len(text) <= self.max_characters:
            return text

        truncated = text[: self.max_characters]

        last_space = truncated.rfind(" ")

        if last_space > 100:
            truncated = truncated[:last_space]

        return truncated.rstrip(" ,;:-") + "..."
