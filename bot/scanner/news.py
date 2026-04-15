import socket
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


def _fetch_articles(symbol: str) -> list:
    articles = []
    cutoff = datetime.now(timezone.utc) - timedelta(hours=_WINDOW_HOURS)
    seen = set()

    for template in _RSS_TEMPLATES:
        url = template.format(symbol=symbol)
        try:
            socket.setdefaulttimeout(5)
            feed = feedparser.parse(url)
            for entry in feed.entries:
                try:
                    pub = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
                    if pub >= cutoff and entry.title not in seen:
                        seen.add(entry.title)
                        articles.append(entry.title)
                except Exception:
                    pass
        except Exception:
            pass

    return articles


class NewsAnalyzer(Analyzer):
    def analyze(self, symbol: str, market_data: MarketData) -> SignalResult:
        articles = _fetch_articles(symbol)

        if not articles:
            return SignalResult(
                analyzer_name="news",
                score=0.5,
                signals={"article_count": 0, "sentiment": 0.0},
            )

        scores = [_score_headline(t) for t in articles]
        sentiment = sum(scores) / len(scores)
        score = (sentiment + 1.0) / 2.0

        if len(articles) > 5:
            score = min(1.0, score + 0.1)

        return SignalResult(
            analyzer_name="news",
            score=round(score, 4),
            signals={"article_count": len(articles), "sentiment": round(sentiment, 4)},
            metadata={"articles": articles[:10]},
        )
