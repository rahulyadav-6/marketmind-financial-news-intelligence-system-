"""
Indian stock and company detection engine.

The detector is designed for financial-news articles and follows a
title-first strategy to reduce false positives from ordinary English
words appearing inside article content.

Detection priority:
1. Exact company-name / alias matches in title.
2. Exact NSE ticker matches in title.
3. Exact company-name / alias matches in article content.
4. Exact NSE ticker matches in article content.

Generic words such as "reliance", "power", "order", "hero", etc. are
not treated as tickers unless they are explicitly mapped to a company.
"""

from __future__ import annotations

import re

from scrapers.base_scraper import NewsArticle


class StockDetector:
    """Detect Indian listed companies and NSE-style stock symbols."""

    # ------------------------------------------------------------------
    # Explicit ticker universe
    # ------------------------------------------------------------------

    KNOWN_TICKERS: set[str] = {
        "RELIANCE",
        "TCS",
        "INFY",
        "HDFCBANK",
        "ICICIBANK",
        "SBIN",
        "AXISBANK",
        "KOTAKBANK",
        "ITC",
        "LT",
        "HINDUNILVR",
        "BHARTIARTL",
        "MARUTI",
        "M&M",
        "SUNPHARMA",
        "TATAMOTORS",
        "TATASTEEL",
        "ADANIENT",
        "ADANIPORTS",
        "BAJFINANCE",
        "BAJAJFINSV",
        "WIPRO",
        "HCLTECH",
        "TECHM",
        "NTPC",
        "POWERGRID",
        "ONGC",
        "COALINDIA",
        "JSWSTEEL",
        "INDUSINDBK",
        "DRREDDY",
        "CIPLA",
        "EICHERMOT",
        "HEROMOTOCO",
        "TVSMOTOR",
        "BEL",
        "HAL",
        "IRCTC",
        "ZOMATO",
        "DLF",
        "PIDILITIND",
        "DMART",
        "TRENT",
        "ASIANPAINT",
        "ULTRACEMCO",
        "NESTLEIND",
        "TITAN",
        # Companies appearing in current ScanX data
        "ETHOS",
        "CREATIVE EYE",
        "CUB",
        "RANJIT SECURITIES",
        "SUDEEP PHARMA",
        "GKW",
        "CANFINHOME",
        "BANARISUG",
    }

    # ------------------------------------------------------------------
    # Company aliases -> normalized identifier
    #
    # Keep aliases explicit. This prevents ordinary English words from
    # accidentally becoming stocks.
    # ------------------------------------------------------------------

    COMPANY_MAP: dict[str, str] = {
        # Large / frequently mentioned companies
        "reliance industries": "RELIANCE",
        "reliance industries limited": "RELIANCE",
        "reliance": "RELIANCE",

        "tata consultancy services": "TCS",
        "tata consultancy services limited": "TCS",
        "tcs": "TCS",

        "infosys": "INFY",
        "infosys limited": "INFY",

        "hdfc bank": "HDFCBANK",
        "hdfc bank limited": "HDFCBANK",

        "icici bank": "ICICIBANK",
        "icici bank limited": "ICICIBANK",

        "state bank of india": "SBIN",
        "sbi": "SBIN",

        "axis bank": "AXISBANK",
        "axis bank limited": "AXISBANK",

        "kotak mahindra bank": "KOTAKBANK",
        "kotak mahindra bank limited": "KOTAKBANK",

        "itc limited": "ITC",

        "larsen & toubro": "LT",
        "larsen and toubro": "LT",
        "larsen & toubro limited": "LT",

        "hindustan unilever": "HINDUNILVR",
        "hindustan unilever limited": "HINDUNILVR",

        "bharti airtel": "BHARTIARTL",
        "bharti airtel limited": "BHARTIARTL",

        "maruti suzuki": "MARUTI",
        "maruti suzuki india": "MARUTI",
        "maruti suzuki india limited": "MARUTI",

        "mahindra & mahindra": "M&M",
        "mahindra and mahindra": "M&M",

        "sun pharmaceutical": "SUNPHARMA",
        "sun pharma": "SUNPHARMA",

        "tata motors": "TATAMOTORS",
        "tata motors limited": "TATAMOTORS",

        "tata steel": "TATASTEEL",
        "tata steel limited": "TATASTEEL",

        "adani enterprises": "ADANIENT",
        "adani enterprises limited": "ADANIENT",

        "adani ports": "ADANIPORTS",
        "adani ports and special economic zone": "ADANIPORTS",

        "bajaj finance": "BAJFINANCE",
        "bajaj finance limited": "BAJFINANCE",

        "bajaj finserv": "BAJAJFINSV",
        "bajaj finserv limited": "BAJAJFINSV",

        "wipro": "WIPRO",
        "wipro limited": "WIPRO",

        "hcl technologies": "HCLTECH",
        "hcltech": "HCLTECH",

        "tech mahindra": "TECHM",
        "tech mahindra limited": "TECHM",

        "ntpc": "NTPC",
        "ntpc limited": "NTPC",

        "power grid": "POWERGRID",
        "power grid corporation": "POWERGRID",
        "power grid corporation of india": "POWERGRID",

        "ongc": "ONGC",
        "oil and natural gas corporation": "ONGC",

        "coal india": "COALINDIA",
        "coal india limited": "COALINDIA",

        "jsw steel": "JSWSTEEL",
        "jsw steel limited": "JSWSTEEL",

        "indusind bank": "INDUSINDBK",
        "indusind bank limited": "INDUSINDBK",

        "dr reddy's": "DRREDDY",
        "dr reddys": "DRREDDY",
        "dr reddy's laboratories": "DRREDDY",

        "cipla": "CIPLA",
        "cipla limited": "CIPLA",

        "eicher motors": "EICHERMOT",
        "eicher motors limited": "EICHERMOT",

        "hero motocorp": "HEROMOTOCO",
        "hero motocorp limited": "HEROMOTOCO",

        "tvs motor": "TVSMOTOR",
        "tvs motor company": "TVSMOTOR",

        "bharat electronics": "BEL",
        "bharat electronics limited": "BEL",

        "hindustan aeronautics": "HAL",
        "hindustan aeronautics limited": "HAL",

        "irctc": "IRCTC",
        "indian railway catering and tourism corporation": "IRCTC",

        "zomato": "ZOMATO",
        "zomato limited": "ZOMATO",

        "dlf": "DLF",
        "dlf limited": "DLF",

        "pidilite industries": "PIDILITIND",
        "pidilite industries limited": "PIDILITIND",

        "avenue supermarts": "DMART",
        "avenue supermarts limited": "DMART",
        "dmart": "DMART",

        "trent": "TRENT",
        "trent limited": "TRENT",

        "asian paints": "ASIANPAINT",
        "asian paints limited": "ASIANPAINT",

        "ultratech cement": "ULTRACEMCO",
        "ultratech cement limited": "ULTRACEMCO",

        "nestle india": "NESTLEIND",
        "nestle india limited": "NESTLEIND",

        "titan company": "TITAN",
        "titan company limited": "TITAN",

        # --------------------------------------------------------------
        # ScanX companies from current test
        # --------------------------------------------------------------

        "ethos": "ETHOS",
        "ethos limited": "ETHOS",

        "creative eye": "CREATIVE EYE",
        "creative eye limited": "CREATIVE EYE",
        "creative eye ltd": "CREATIVE EYE",

        "city union bank": "CUB",
        "city union bank limited": "CUB",

        "ranjit securities": "RANJIT SECURITIES",
        "ranjit securities limited": "RANJIT SECURITIES",

        "sudeep pharma": "SUDEEP PHARMA",
        "sudeep pharma limited": "SUDEEP PHARMA",

        "gkw": "GKW",
        "gkw limited": "GKW",

        "can fin homes": "CANFINHOME",
        "can fin homes limited": "CANFINHOME",

        "bannari amman sugars": "BANARISUG",
        "bannari amman sugars limited": "BANARISUG",
    }

    # ------------------------------------------------------------------
    # Aliases that are too generic to safely detect from article body.
    # These can still be detected from the title if they occur as a
    # proper company phrase.
    # ------------------------------------------------------------------

    BODY_UNSAFE_ALIASES: set[str] = {
        "reliance",
        "sbi",
        "tcs",
        "itc",
        "trent",
        "dlf",
        "hero",
        "power",
        "hal",
        "bel",
        "cub",
    }

    def detect(self, article: NewsArticle) -> list[str]:
        """
        Detect companies/stocks mentioned in an article.

        The title receives priority because it generally contains the
        company directly responsible for the news event.
        """

        title = self._normalize_text(article.title or "")
        content = self._normalize_text(article.content or "")

        found: set[str] = set()

        # --------------------------------------------------------------
        # 1. Strongest signal: company name in title
        # --------------------------------------------------------------

        for company_name, ticker in self.COMPANY_MAP.items():
            if self._contains_phrase(title, company_name):
                found.add(ticker)

        # --------------------------------------------------------------
        # 2. Explicit ticker in title
        # --------------------------------------------------------------

        found.update(
            self._detect_tickers(
                title,
                allow_generic=True,
            )
        )

        # --------------------------------------------------------------
        # 3. Company name in body
        # --------------------------------------------------------------

        for company_name, ticker in self.COMPANY_MAP.items():
            if company_name in self.BODY_UNSAFE_ALIASES:
                continue

            if self._contains_phrase(content, company_name):
                found.add(ticker)

        # --------------------------------------------------------------
        # 4. Explicit ticker in body
        # --------------------------------------------------------------

        found.update(
            self._detect_tickers(
                content,
                allow_generic=False,
            )
        )

        return sorted(found)

    def apply(self, article: NewsArticle) -> NewsArticle:
        """Detect stocks and attach them to the NewsArticle."""

        article.stocks = self.detect(article)
        return article

    def detect_text(
        self,
        title: str,
        content: str = "",
    ) -> list[str]:
        """
        Convenience method for detecting stocks from raw text.
        """

        article = NewsArticle(
            title=title,
            url="",
            published=None,
            author=None,
            category=None,
            content=content,
            source="",
        )

        return self.detect(article)

    def _detect_tickers(
        self,
        text: str,
        allow_generic: bool,
    ) -> set[str]:
        """
        Detect explicit ticker-like tokens.

        Generic aliases are disabled in article body text to prevent
        false positives.
        """

        found: set[str] = set()

        upper_text = text.upper()

        for ticker in self.KNOWN_TICKERS:
            if not allow_generic:
                generic = {
                    value.upper()
                    for value in self.BODY_UNSAFE_ALIASES
                }

                if ticker in generic:
                    continue

            pattern = (
                rf"(?<![A-Z0-9])"
                rf"{re.escape(ticker)}"
                rf"(?![A-Z0-9])"
            )

            if re.search(pattern, upper_text):
                found.add(ticker)

        return found

    @staticmethod
    def _normalize_text(text: str) -> str:
        """Normalize whitespace and punctuation for matching."""

        text = text.lower()

        # Normalize common ampersand variations.
        text = text.replace("&", " and ")

        # Remove markdown links but preserve their visible text.
        text = re.sub(
            r"\[([^\]]+)\]\([^)]+\)",
            r"\1",
            text,
        )

        # Normalize whitespace.
        text = re.sub(
            r"\s+",
            " ",
            text,
        )

        return text.strip()

    @staticmethod
    def _contains_phrase(
        text: str,
        phrase: str,
    ) -> bool:
        """
        Safely detect a company phrase.

        Word boundaries prevent partial matches such as:
        "ethos" matching "ethosomething".
        """

        phrase = phrase.lower().strip()

        if not phrase:
            return False

        escaped = re.escape(phrase)

        return bool(
            re.search(
                rf"(?<![a-z0-9]){escaped}(?![a-z0-9])",
                text,
            )
        )