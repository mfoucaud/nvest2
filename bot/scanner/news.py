import feedparser
from datetime import datetime, timedelta, timezone
from .models import MarketData, SignalResult
from .base import Analyzer


POSITIVE_KEYWORDS = [
    "beat", "surge", "rally", "upgrade", "profit", "growth", "buy",
    "bullish", "record", "breakout", "exceed", "raise", "strong",
    "outperform", "gain", "rise", "boost", "dividend", "expansion", "approve",
]

NEGATIVE_KEYWORDS = [
    "miss", "drop", "downgrade", "loss", "warning", "bearish", "sell",
    "cut", "recall", "fraud", "decline", "fall", "weak", "disappoint",
    "layoff", "lawsuit", "investigation", "concern", "risk", "fail",
]

_RSS_TEMPLATES = [
    "https://feeds.finance.yahoo.com/rss/2.0/headline?s={symbol}&region=US&lang=en-US",
    "https://finviz.com/rss.ashx?t={symbol}",
]

_WINDOW_HOURS = 24


def _score_headline(title: str) -> float:
    t = title.lower()
    pos = sum(1 for kw in POSITIVE_KEYWORDS if kw in t)
    neg = sum(1 for kw in NEGATIVE_KEYWORDS if kw in t)
    total = pos + neg
    if total == 0:
        return 0.0
    return (pos - neg) / total
