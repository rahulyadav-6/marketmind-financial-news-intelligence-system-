"""
Temporary integration test for the Mint scraper.

This test verifies that the scraper can reach Mint, discover article
URLs, and parse a small number of articles.
"""

from scrapers.mint import MintScraper


def main() -> None:
    """Run the Mint scraper integration test."""

    print("=" * 60)
    print("MINT SCRAPER TEST")
    print("=" * 60)

    scraper = MintScraper(
        timeout=20,
        max_articles=3,
    )

    print(f"Source: {scraper.source_name}")
    print(f"Listing URL: {scraper.BASE_URL}")
    print()
    print("Fetching Mint...")
    print()

    articles = scraper.fetch_latest()

    print(f"Articles successfully parsed: {len(articles)}")
    print()

    for index, article in enumerate(articles, start=1):
        print(f"--- Article {index} ---")
        print(f"Title: {article.title}")
        print(f"URL: {article.url}")
        print(f"Published: {article.published}")
        print(f"Author: {article.author}")
        print(f"Source: {article.source}")
        print(f"Content characters: {len(article.content)}")
        print()


if __name__ == "__main__":
    main()