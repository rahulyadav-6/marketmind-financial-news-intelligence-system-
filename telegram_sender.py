"""
Telegram notification sender for TXD Market News.
"""

from __future__ import annotations

import html
from typing import Optional

import requests

from config import settings


class TelegramSender:
    """Send formatted financial news messages to Telegram."""

    TELEGRAM_API_URL = "https://api.telegram.org/bot{}/sendMessage"

    def __init__(
        self,
        bot_token: Optional[str] = None,
        chat_id: Optional[str] = None,
    ) -> None:

        self.bot_token = (
            bot_token
            or settings.telegram_bot_token
        )

        self.chat_id = (
            chat_id
            or settings.telegram_chat_id
        )

        if not self.bot_token:
            raise ValueError(
                "TELEGRAM_BOT_TOKEN is missing from .env"
            )

        if not self.chat_id:
            raise ValueError(
                "TELEGRAM_CHAT_ID is missing from .env"
            )

        self.api_url = self.TELEGRAM_API_URL.format(
            self.bot_token
        )

    @staticmethod
    def _clean(value: object) -> str:
        """
        Escape dynamic text so Telegram HTML formatting
        remains valid.
        """

        if value is None:
            return ""

        return html.escape(
            str(value).strip(),
            quote=False,
        )

    def send_message(
        self,
        message: str,
    ) -> bool:
        """
        Send an HTML-formatted message to Telegram.
        """

        payload = {
            "chat_id": self.chat_id,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": False,
        }

        response = requests.post(
            self.api_url,
            data=payload,
            timeout=20,
        )

        response.raise_for_status()

        result = response.json()

        if not result.get("ok"):
            raise RuntimeError(
                f"Telegram API error: {result}"
            )

        return True

    def send_news(
        self,
        title: str,
        summary: str,
        source: str,
        category: str,
        url: str,
        stocks: Optional[str] = None,
    ) -> bool:
        """
        Send a professionally formatted news alert.
        """

        safe_title = self._clean(title)
        safe_summary = self._clean(summary)
        safe_source = self._clean(source)
        safe_category = self._clean(category)
        safe_stocks = self._clean(stocks)

        message_parts = [
            "<b>TXD MARKET NEWS</b>",
            "",
            f"<b>{safe_title}</b>",
            "",
            f"📌 <b>Source:</b> {safe_source}",
            f"🏷️ <b>Category:</b> {safe_category}",
        ]

        if safe_stocks:
            message_parts.append(
                f"📈 <b>Stock:</b> {safe_stocks}"
            )

        message_parts.extend(
            [
                "",
                "📝 <b>Summary:</b>",
                safe_summary,
                "",
                f'🔗 <a href="{html.escape(url, quote=True)}">'
                "Read Full Article</a>",
            ]
        )

        message = "\n".join(message_parts)

        return self.send_message(message)