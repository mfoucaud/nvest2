import pytest
from bot.scanner.news import _score_headline, POSITIVE_KEYWORDS, NEGATIVE_KEYWORDS


class TestScoreHeadline:
    def test_positive_headline(self):
        score = _score_headline("AAPL beats earnings, stock surges to record high")
        assert score > 0

    def test_negative_headline(self):
        score = _score_headline("TSLA misses revenue, stock drops on loss warning")
        assert score < 0

    def test_neutral_headline(self):
        score = _score_headline("Company announces quarterly results")
        assert score == 0.0

    def test_mixed_headline_in_range(self):
        score = _score_headline("Strong growth but also a loss warning")
        assert -1.0 <= score <= 1.0

    def test_case_insensitive(self):
        assert _score_headline("BEAT") == _score_headline("beat")

    def test_positive_keywords_not_empty(self):
        assert len(POSITIVE_KEYWORDS) >= 10

    def test_negative_keywords_not_empty(self):
        assert len(NEGATIVE_KEYWORDS) >= 10


import time
from unittest.mock import patch, MagicMock
from bot.scanner.news import _fetch_articles, NewsAnalyzer
from bot.scanner.models import MarketData, SignalResult
import numpy as np


def _make_feed(titles):
    entries = []
    for title in titles:
        entry = MagicMock()
        entry.title = title
        entry.published_parsed = time.gmtime()  # maintenant
        entries.append(entry)
    feed = MagicMock()
    feed.entries = entries
    return feed


def make_market_data_news():
    closes = np.array([100.0] * 50, dtype=float)
    return MarketData(
        symbol="AAPL",
        closes=closes,
        highs=closes,
        lows=closes,
        volumes=np.array([1_000_000.0] * 50, dtype=float),
        current_price=100.0,
    )


class TestFetchArticles:
    def test_returns_titles_from_feed(self):
        with patch("bot.scanner.news.feedparser.parse") as mock_parse:
            mock_parse.return_value = _make_feed(["AAPL beats earnings", "Market rally"])
            articles = _fetch_articles("AAPL")
        assert "AAPL beats earnings" in articles

    def test_empty_on_exception(self):
        with patch("bot.scanner.news.feedparser.parse", side_effect=Exception("network error")):
            articles = _fetch_articles("AAPL")
        assert articles == []

    def test_returns_list(self):
        with patch("bot.scanner.news.feedparser.parse") as mock_parse:
            mock_parse.return_value = _make_feed(["headline 1", "headline 2"])
            articles = _fetch_articles("AAPL")
        assert isinstance(articles, list)


class TestNewsAnalyzer:
    def setup_method(self):
        self.analyzer = NewsAnalyzer()

    def test_returns_signal_result(self):
        with patch("bot.scanner.news._fetch_articles", return_value=[]):
            result = self.analyzer.analyze("AAPL", make_market_data_news())
        assert isinstance(result, SignalResult)
        assert result.analyzer_name == "news"

    def test_score_neutral_when_no_articles(self):
        with patch("bot.scanner.news._fetch_articles", return_value=[]):
            result = self.analyzer.analyze("AAPL", make_market_data_news())
        assert result.score == 0.5

    def test_positive_articles_score_above_half(self):
        titles = ["AAPL beats earnings and surges", "Strong growth rally continues"]
        with patch("bot.scanner.news._fetch_articles", return_value=titles):
            result = self.analyzer.analyze("AAPL", make_market_data_news())
        assert result.score > 0.5

    def test_negative_articles_score_below_half(self):
        titles = ["AAPL misses revenue, drops on loss warning", "Downgrade issued, weak outlook"]
        with patch("bot.scanner.news._fetch_articles", return_value=titles):
            result = self.analyzer.analyze("AAPL", make_market_data_news())
        assert result.score < 0.5

    def test_score_in_range(self):
        titles = ["headline one", "headline two"]
        with patch("bot.scanner.news._fetch_articles", return_value=titles):
            result = self.analyzer.analyze("AAPL", make_market_data_news())
        assert 0.0 <= result.score <= 1.0

    def test_volume_bonus_applied(self):
        titles = ["beat"] * 6  # > 5 articles positifs
        with patch("bot.scanner.news._fetch_articles", return_value=titles):
            result = self.analyzer.analyze("AAPL", make_market_data_news())
        assert result.signals["article_count"] == 6
