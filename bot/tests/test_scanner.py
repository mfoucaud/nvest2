import numpy as np
import pytest
from unittest.mock import patch, MagicMock
from bot.scanner.scanner import run_scan
from bot.scanner.models import ScanResult
from bot.config import BotConfig


def _make_mock_market_data(symbol="TEST"):
    closes = np.array([100 + i * 0.5 for i in range(210)], dtype=float)
    return MagicMock(
        symbol=symbol,
        closes=closes,
        highs=closes * 1.01,
        lows=closes * 0.99,
        volumes=np.array([1_000_000.0] * 210, dtype=float),
        current_price=float(closes[-1]),
    )


class TestRunScan:
    def setup_method(self):
        self.config = BotConfig()
        self.config.alpaca.api_key = "test_key"
        self.config.alpaca.api_secret = "test_secret"

    def test_returns_list_of_scan_results(self):
        with patch("bot.scanner.scanner._fetch_market_data", return_value=_make_mock_market_data()), \
             patch("bot.scanner.scanner.get_candidates", return_value=["AAPL", "MSFT"]), \
             patch("bot.scanner.news._fetch_articles", return_value=[]):
            results = run_scan(self.config)
        assert isinstance(results, list)
        assert all(isinstance(r, ScanResult) for r in results)

    def test_results_sorted_by_score_desc(self):
        with patch("bot.scanner.scanner._fetch_market_data", return_value=_make_mock_market_data()), \
             patch("bot.scanner.scanner.get_candidates", return_value=["AAPL", "MSFT"]), \
             patch("bot.scanner.news._fetch_articles", return_value=[]):
            results = run_scan(self.config)
        scores = [r.score for r in results]
        assert scores == sorted(scores, reverse=True)

    def test_skips_symbol_on_fetch_error(self):
        with patch("bot.scanner.scanner._fetch_market_data", side_effect=Exception("timeout")), \
             patch("bot.scanner.scanner.get_candidates", return_value=["AAPL"]):
            results = run_scan(self.config)
        assert results == []

    def test_skips_symbol_with_insufficient_data(self):
        short_data = MagicMock(
            symbol="TEST",
            closes=np.array([100.0] * 5, dtype=float),
            highs=np.array([101.0] * 5, dtype=float),
            lows=np.array([99.0] * 5, dtype=float),
            volumes=np.array([1_000_000.0] * 5, dtype=float),
            current_price=100.0,
        )
        with patch("bot.scanner.scanner._fetch_market_data", return_value=short_data), \
             patch("bot.scanner.scanner.get_candidates", return_value=["AAPL"]):
            results = run_scan(self.config)
        assert results == []
