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
