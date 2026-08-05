"""
Financial news categorization engine.
"""

from scrapers.base_scraper import NewsArticle


class Categorizer:
    """Categorize financial news articles using keyword scoring."""

    CATEGORIES = {
        "Earnings": {
            "earnings",
            "results",
            "quarterly results",
            "profit",
            "net profit",
            "revenue",
            "ebitda",
            "eps",
            "financial results",
            "fy26",
            "fy25",
        },
        "Corporate Action": {
            "dividend",
            "bonus",
            "stock split",
            "share split",
            "buyback",
            "rights issue",
            "fund raising",
            "fundraising",
            "preferential issue",
            "agm",
            "egm",
            "board meeting",
            "merger",
            "acquisition",
            "demerger",
            "joint venture",
        },
        "Markets": {
            "nifty",
            "sensex",
            "bse",
            "nse",
            "stock market",
            "share market",
            "market rally",
            "market crash",
            "market wrap",
            "market update",
            "equity market",
            "indices",
            "index",
        },
        "Stocks": {
            "shares",
            "stock",
            "stocks",
            "share price",
            "stock price",
            "target price",
            "brokerage",
            "upgrade",
            "downgrade",
            "buy rating",
            "sell rating",
            "hold rating",
        },
        "IPO": {
            "ipo",
            "initial public offering",
            "subscription",
            "price band",
            "anchor investor",
            "anchor investors",
        },
        "Regulatory": {
            "sebi",
            "rbi",
            "regulator",
            "regulatory",
            "compliance",
            "circular",
            "regulation",
            "penalty",
            "fine",
            "investigation",
            "approval",
        },
        "Economy": {
            "gdp",
            "inflation",
            "interest rate",
            "repo rate",
            "monetary policy",
            "fiscal policy",
            "economy",
            "economic growth",
            "industrial production",
            "unemployment",
        },
        "Global Markets": {
            "wall street",
            "dow jones",
            "nasdaq",
            "s&p 500",
            "us markets",
            "global markets",
            "asian markets",
            "european markets",
            "oil prices",
            "forex",
        },
        "Commodities": {
            "crude oil",
            "natural gas",
            "gold prices",
            "silver prices",
            "copper",
            "commodity",
            "commodities",
        },
    }

    def categorize(self, article: NewsArticle) -> str:
        """Return the strongest category for an article."""

        text = self._build_text(article)
        title = (article.title or "").lower()

        scores = {
            category: 0
            for category in self.CATEGORIES
        }

        for category, keywords in self.CATEGORIES.items():
            for keyword in keywords:
                if keyword in text:
                    if keyword in title:
                        scores[category] += 3
                    else:
                        scores[category] += 1

        if not any(scores.values()):
            return "Other"

        return max(scores, key=scores.get)

    def apply(self, article: NewsArticle) -> NewsArticle:
        """Apply category classification to an article."""

        article.detected_category = self.categorize(article)
        return article

    @staticmethod
    def _build_text(article: NewsArticle) -> str:
        """Build searchable article text."""

        return " ".join(
            [
                article.title or "",
                article.category or "",
                article.content or "",
            ]
        ).lower()