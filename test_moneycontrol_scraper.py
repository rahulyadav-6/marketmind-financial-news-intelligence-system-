"""
Temporary integration test for the Moneycontrol scraper.

This test verifies that Moneycontrol can be reached and that the
scraper can discover and parse recent articles.
"""

from scrapers.moneycontrol import MoneycontrolScraper


def main() -> None:
    """Run the Moneycontrol scraper integration test."""

    print("=" * 60)
    print("MONEYCONTROL SCRAPER TEST")
    print("=" * 60)

    scraper = MoneycontrolScraper(
        timeout=20,
        max_articles=3,
    )

    print(f"Source: {scraper.source_name}")
    print(f"Listing URL: {scraper.BASE_URL}")
    print()
    print("Fetching Moneycontrol...")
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