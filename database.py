"""
SQLite database layer for the Financial News Intelligence System.

This module manages local storage of financial news articles and provides
helper methods for duplicate detection and article persistence.
"""

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


class NewsDatabase:
    """
    Manage the SQLite database used by the news intelligence system.

    Attributes:
        database_path: Absolute path to the SQLite database file.
    """

    def __init__(self, database_path: Path) -> None:
        """
        Initialize the database manager.

        Args:
            database_path: Path where the SQLite database will be stored.
        """

        self.database_path = database_path

        # Ensure the parent directory exists.
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

        # Create the database and required tables.
        self.initialize_database()

    def _connect(self) -> sqlite3.Connection:
        """
        Create a connection to the SQLite database.

        Returns:
            A configured SQLite connection.
        """

        connection = sqlite3.connect(
            self.database_path,
            timeout=30,
        )

        # Return database rows as dictionary-like objects.
        connection.row_factory = sqlite3.Row

        # Enable foreign-key enforcement.
        connection.execute("PRAGMA foreign_keys = ON;")

        return connection

    def initialize_database(self) -> None:
        """
        Create the news table and indexes if they do not already exist.
        """

        create_table_query = """
        CREATE TABLE IF NOT EXISTS news (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            summary TEXT,
            url TEXT NOT NULL UNIQUE,
            published TEXT,
            source TEXT NOT NULL,
            category TEXT,
            stocks TEXT,
            hash TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL
        );
        """

        create_indexes_query = """
        CREATE INDEX IF NOT EXISTS idx_news_published
        ON news(published);

        CREATE INDEX IF NOT EXISTS idx_news_source
        ON news(source);

        CREATE INDEX IF NOT EXISTS idx_news_category
        ON news(category);

        CREATE INDEX IF NOT EXISTS idx_news_hash
        ON news(hash);
        """

        with closing(self._connect()) as connection:
            with connection:
                connection.execute(create_table_query)
                connection.executescript(create_indexes_query)

    def article_exists_by_url(self, url: str) -> bool:
        """
        Check whether an article URL already exists.

        Args:
            url: Article URL to search for.

        Returns:
            True if the URL already exists, otherwise False.
        """

        query = """
        SELECT 1
        FROM news
        WHERE url = ?
        LIMIT 1;
        """

        with closing(self._connect()) as connection:
            result = connection.execute(query, (url,)).fetchone()

        return result is not None

    def article_exists_by_hash(self, article_hash: str) -> bool:
        """
        Check whether an article content hash already exists.

        Args:
            article_hash: SHA-based hash of the article content.

        Returns:
            True if the hash already exists, otherwise False.
        """

        query = """
        SELECT 1
        FROM news
        WHERE hash = ?
        LIMIT 1;
        """

        with closing(self._connect()) as connection:
            result = connection.execute(query, (article_hash,)).fetchone()

        return result is not None

    def save_news(
        self,
        title: str,
        summary: str,
        url: str,
        published: Optional[str],
        source: str,
        category: str,
        stocks: str,
        article_hash: str,
    ) -> bool:
        """
        Save a processed news article to SQLite.

        Duplicate URLs or hashes are ignored safely.

        Args:
            title: Article title.
            summary: Generated article summary.
            url: Article URL.
            published: Original publication timestamp.
            source: News source.
            category: Detected news category.
            stocks: Comma-separated stock symbols.
            article_hash: Unique content hash.

        Returns:
            True if the article was inserted, otherwise False.
        """

        created_at = datetime.now(timezone.utc).isoformat()

        query = """
        INSERT OR IGNORE INTO news (
            title,
            summary,
            url,
            published,
            source,
            category,
            stocks,
            hash,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """

        values = (
            title,
            summary,
            url,
            published,
            source,
            category,
            stocks,
            article_hash,
            created_at,
        )

        with closing(self._connect()) as connection:
            with connection:
                cursor = connection.execute(query, values)

        return cursor.rowcount == 1

    def get_news_count(self) -> int:
        """
        Return the total number of stored news articles.

        Returns:
            Number of records in the news table.
        """

        query = "SELECT COUNT(*) FROM news;"

        with closing(self._connect()) as connection:
            result = connection.execute(query).fetchone()

        return int(result[0])

    def get_latest_news(self, limit: int = 10) -> list[sqlite3.Row]:
        """
        Retrieve the latest stored news articles.

        Args:
            limit: Maximum number of records to return.

        Returns:
            List of SQLite rows ordered by creation time.
        """

        query = """
        SELECT
            id,
            title,
            summary,
            url,
            published,
            source,
            category,
            stocks,
            hash,
            created_at
        FROM news
        ORDER BY created_at DESC
        LIMIT ?;
        """

        with closing(self._connect()) as connection:
            results = connection.execute(query, (limit,)).fetchall()

        return results