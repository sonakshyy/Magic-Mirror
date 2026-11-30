"""
ai/real_time.py — Fetches live weather and news data.
"""
from __future__ import annotations

import logging
import requests
from datetime import datetime
from core.config import (
    OPENWEATHER_API_KEY, WEATHER_CITY, WEATHER_UNITS,
    NEWS_API_KEY, NEWS_COUNTRY, NEWS_MAX_ITEMS,
)

logger = logging.getLogger(__name__)

_OW_URL   = "https://api.openweathermap.org/data/2.5/weather"
_NEWS_URL = "https://newsapi.org/v2/top-headlines"
_TIMEOUT  = 6  # seconds


class RealTimeData:

    # ── Weather ───────────────────────────────────────────────────────────────

    def get_weather(self) -> dict | None:
        if not OPENWEATHER_API_KEY:
            logger.warning("OPENWEATHER_API_KEY not set.")
            return self._mock_weather()
        try:
            resp = requests.get(
                _OW_URL,
                params={
                    "q":     WEATHER_CITY,
                    "appid": OPENWEATHER_API_KEY,
                    "units": WEATHER_UNITS,
                },
                timeout=_TIMEOUT,
            )
            resp.raise_for_status()
            d = resp.json()
            return {
                "city":        d["name"],
                "temp":        round(d["main"]["temp"]),
                "feels_like":  round(d["main"]["feels_like"]),
                "humidity":    d["main"]["humidity"],
                "description": d["weather"][0]["description"].capitalize(),
                "icon_code":   d["weather"][0]["icon"],
                "wind_speed":  d["wind"]["speed"],
            }
        except Exception as e:
            logger.error("Weather fetch failed: %s", e)
            return self._mock_weather()

    @staticmethod
    def _mock_weather() -> dict:
        return {
            "city":        WEATHER_CITY,
            "temp":        28,
            "feels_like":  31,
            "humidity":    65,
            "description": "Partly cloudy",
            "icon_code":   "02d",
            "wind_speed":  3.5,
        }

    # ── News ──────────────────────────────────────────────────────────────────

    def get_news(self) -> list[dict] | None:
        if not NEWS_API_KEY:
            logger.warning("NEWS_API_KEY not set — returning mock headlines.")
            return self._mock_news()
        try:
            resp = requests.get(
                _NEWS_URL,
                params={
                    "country":  NEWS_COUNTRY,
                    "apiKey":   NEWS_API_KEY,
                    "pageSize": NEWS_MAX_ITEMS,
                },
                timeout=_TIMEOUT,
            )
            resp.raise_for_status()
            articles = resp.json().get("articles", [])
            return [
                {
                    "title":       a["title"],
                    "source":      a["source"]["name"],
                    "description": a.get("description", ""),
                }
                for a in articles
                if a.get("title")
            ][:NEWS_MAX_ITEMS]
        except Exception as e:
            logger.error("News fetch failed: %s", e)
            return self._mock_news()

    @staticmethod
    def _mock_news() -> list[dict]:
        return [
            {"title": "India advances in global tech leadership", "source": "TechNews"},
            {"title": "Monsoon arrives early in several states",   "source": "WeatherIn"},
            {"title": "Stock markets reach all-time highs",        "source": "Finance"},
            {"title": "Cricket team wins crucial match",           "source": "Sports"},
            {"title": "New AI model beats benchmarks globally",    "source": "AI Daily"},
        ]

    # ── Time / Date ───────────────────────────────────────────────────────────

    @staticmethod
    def get_time_date() -> dict:
        now = datetime.now()
        return {
            "time": now.strftime("%I:%M %p"),
            "date": now.strftime("%A, %B %d %Y"),
        }
