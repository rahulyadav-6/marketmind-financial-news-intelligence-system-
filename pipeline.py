
"""
Financial News Intelligence System - Processing Pipeline.

Sources:
    ScanX
    Mint

Pipeline:
    Scrapers
        ↓
    Summarizer
        ↓
    Categorizer
        ↓
    Stock Detector
        ↓
    Article Hash
        ↓
    Duplicate Check
        ↓
    SQLite Database
        ↓
    Telegram Notification
"""

from __future__ import annotations

from loguru import logger

from categorizer import Categorizer
from config import DATABASE_PATH, ensure_directories
from database import NewsDatabase
from scrapers.base_scraper import NewsArticle
from scrapers.mint import MintScraper
from scrapers.scanx import ScanXScraper
from stock_detector import StockDetector
from summarizer import Summarizer
from telegram_sender import TelegramSender
from utils import generate_article_hash


class NewsPipeline:
    """Run the complete financial-news processing pipeline."""

    def __init__(
        self,
        max_articles_per_source: int = 5,
    ) -> None:
        ensure_directories()

        # ----------------------------------------------------------
        # News Sources
        # ----------------------------------------------------------

        self.scanx_scraper = ScanXScraper(
            max_articles=max_articles_per_source,
        )

        self.mint_scraper = MintScraper(
            max_articles=max_articles_per_source,
        )

        # ----------------------------------------------------------
        # Processing Engines
        # ----------------------------------------------------------

        self.summarizer = Summarizer(
            max_sentences=3,
            max_characters=600,
        )

        self.categorizer = Categorizer()
        self.stock_detector = StockDetector()

        # ----------------------------------------------------------
        # Database
        # ----------------------------------------------------------

        self.database = NewsDatabase(
            DATABASE_PATH,
        )

        # ----------------------------------------------------------
        # Telegram
        # ----------------------------------------------------------

        self.telegram = TelegramSender()

    def process_article(
        self,
        article: NewsArticle,
    ) -> bool:
        """
        Process and save one article.

        Returns:
            True when a new article is saved.
            False when the article is duplicate or processing fails.
        """

        try:
            # ------------------------------------------------------
            # 1. Generate Summary
            # ------------------------------------------------------

            article.summary = self.summarizer.summarize(
                article,
            )

            # ------------------------------------------------------
            # 2. Categorize
            # ------------------------------------------------------

            article.detected_category = (
                self.categorizer.categorize(
                    article,
                )
            )

            # ------------------------------------------------------
            # 3. Detect Stocks
            # ------------------------------------------------------

            article.stocks = self.stock_detector.detect(
                article,
            )

            # ------------------------------------------------------
            # 4. Generate Article Hash
            # ------------------------------------------------------

            article.article_hash = generate_article_hash(
                article.title,
                article.content,
            )

            # ------------------------------------------------------
            # 5. Duplicate Check - URL
            # ------------------------------------------------------

            if self.database.article_exists_by_url(
                article.url,
            ):
                logger.info(
                    "Duplicate URL skipped: {}",
                    article.title,
                )
                return False

            # ------------------------------------------------------
            # 6. Duplicate Check - Content Hash
            # ------------------------------------------------------

            if self.database.article_exists_by_hash(
                article.article_hash,
            ):
                logger.info(
                    "Duplicate content skipped: {}",
                    article.title,
                )
                return False

            # ------------------------------------------------------
            # 7. Save to SQLite
            # ------------------------------------------------------

            saved = self.database.save_news(
                title=article.title,
                summary=article.summary or "",
                url=article.url,
                published=article.published,
                source=article.source,
                category=article.detected_category or "Other",
                stocks=", ".join(article.stocks),
                article_hash=article.article_hash,
            )

            if not saved:
                return False

            logger.info(
                "Saved article: {}",
                article.title,
            )

            # ------------------------------------------------------
            # 8. Telegram Notification
            # ------------------------------------------------------

            try:
                message = self._format_telegram_message(
                    article,
                )

                sent = self.telegram.send_message(
                    message,
                )

                if sent:
                    logger.info(
                        "Telegram notification sent: {}",
                        article.title,
                    )
                else:
                    logger.warning(
                        "Telegram notification failed: {}",
                        article.title,
                    )

            except Exception:
                logger.exception(
                    "Telegram notification error: {}",
                    article.title,
                )

            return True

        except Exception:
            logger.exception(
                "Failed processing article: {}",
                article.title,
            )
            return False

    @staticmethod
    def _format_telegram_message(
        article: NewsArticle,
    ) -> str:
        """Format a financial news article for Telegram."""

        stocks = ", ".join(article.stocks)

        message = (
            "📰 <b>TXD MARKET NEWS</b>\n\n"
            f"<b>{article.title}</b>\n\n"
            f"📌 <b>Source:</b> {article.source}\n"
            f"🏷️ <b>Category:</b> "
            f"{article.detected_category or 'Other'}\n"
        )

        if stocks:
            message += (
                f"📈 <b>Stocks:</b> {stocks}\n"
            )

        message += (
            "\n"
            f"📝 <b>Summary:</b>\n"
            f"{article.summary or 'Summary unavailable.'}\n\n"
            f"🔗 <a href=\"{article.url}\">Read Full Article</a>"
        )

        return message

    def fetch_all_sources(self) -> list[NewsArticle]:
        """Fetch articles from ScanX and Mint."""

        all_articles: list[NewsArticle] = []

        # ----------------------------------------------------------
        # ScanX
        # ----------------------------------------------------------

        try:
            logger.info(
                "Fetching news from ScanX...",
            )

            scanx_articles = (
                self.scanx_scraper.fetch_latest()
            )

            logger.info(
                "ScanX returned {} articles",
                len(scanx_articles),
            )

            all_articles.extend(
                scanx_articles,
            )

        except Exception:
            logger.exception(
                "ScanX scraper failed",
            )

        # ----------------------------------------------------------
        # Mint
        # ----------------------------------------------------------

        try:
            logger.info(
                "Fetching news from Mint...",
            )

            mint_articles = (
                self.mint_scraper.fetch_latest()
            )

            logger.info(
                "Mint returned {} articles",
                len(mint_articles),
            )

            all_articles.extend(
                mint_articles,
            )

        except Exception:
            logger.exception(
                "Mint scraper failed",
            )

        return all_articles

    def run_once(self) -> dict[str, int]:
        """
        Fetch and process one complete batch from all sources.

        Returns:
            Processing statistics.
        """

        logger.info(
            "Starting financial news pipeline",
        )

        # ----------------------------------------------------------
        # Fetch from ScanX + Mint
        # ----------------------------------------------------------

        articles = self.fetch_all_sources()

        stats = {
            "fetched": len(articles),
            "saved": 0,
            "duplicates": 0,
            "failed": 0,
        }

        # ----------------------------------------------------------
        # Process Articles
        # ----------------------------------------------------------

        for article in articles:
            try:
                saved = self.process_article(
                    article,
                )

                if saved:
                    stats["saved"] += 1
                else:
                    stats["duplicates"] += 1

            except Exception:
                stats["failed"] += 1

        # ----------------------------------------------------------
        # Final Statistics
        # ----------------------------------------------------------

        logger.info(
            "Pipeline complete | fetched={} saved={} "
            "duplicates={} failed={}",
            stats["fetched"],
            stats["saved"],
            stats["duplicates"],
            stats["failed"],
        )

        return stats


def main() -> None:
    """Run one manual pipeline cycle."""

    pipeline = NewsPipeline(
        max_articles_per_source=5,
    )

    stats = pipeline.run_once()

    print("\n" + "=" * 60)
    print("TXD FINANCIAL NEWS PIPELINE")
    print("=" * 60)
    print("Sources:    ScanX + Mint")
    print(f"Fetched:    {stats['fetched']}")
    print(f"Saved:      {stats['saved']}")
    print(f"Duplicates: {stats['duplicates']}")
    print(f"Failed:     {stats['failed']}")
    print("=" * 60)


if __name__ == "__main__":
    main()

