import numpy as np
import pytest
from bot.scanner.technical import _rsi, _sma, _bollinger, _rolling_ema, _macd, _relative_volume


def make_closes(n=50, start=100.0, step=0.5):
    return np.array([start + i * step for i in range(n)], dtype=float)


class TestRsi:
    def test_oversold(self):
        closes = np.array([100 - i * 2 for i in range(20)], dtype=float)
        assert _rsi(closes) < 35

    def test_overbought(self):
        closes = np.array([100 + i * 2 for i in range(20)], dtype=float)
        assert _rsi(closes) > 65

    def test_alternating_returns_neutral(self):
        closes = np.array([100 + (1 if i % 2 == 0 else -1) for i in range(20)], dtype=float)
        rsi = _rsi(closes)
        assert 30 <= rsi <= 70

    def test_not_enough_data_returns_neutral(self):
        closes = np.array([100.0, 101.0], dtype=float)
        assert _rsi(closes) == 50.0

    def test_range(self):
        closes = make_closes(30)
        rsi = _rsi(closes)
        assert 0 <= rsi <= 100

    def test_flat_series_returns_neutral(self):
        closes = np.array([100.0] * 20, dtype=float)
        assert _rsi(closes) == pytest.approx(50.0)


class TestSma:
    def test_basic(self):
        closes = np.array([1, 2, 3, 4, 5], dtype=float)
        assert _sma(closes, 3) == pytest.approx(4.0)

    def test_insufficient_data_returns_last(self):
        closes = np.array([42.0], dtype=float)
        assert _sma(closes, 10) == pytest.approx(42.0)


class TestBollinger:
    def test_price_below_lower_band(self):
        closes = np.array([100.0] * 19 + [80.0], dtype=float)
        lower, mid, upper = _bollinger(closes)
        assert lower < mid < upper
        assert lower > 80.0

    def test_price_above_upper_band(self):
        closes = np.array([100.0] * 19 + [120.0], dtype=float)
        lower, mid, upper = _bollinger(closes)
        assert upper < 120.0

    def test_returns_three_floats(self):
        result = _bollinger(make_closes(20))
        assert len(result) == 3
        assert all(isinstance(v, float) for v in result)


class TestRollingEma:
    def test_single_value(self):
        ema = _rolling_ema(np.array([5.0]), 3)
        assert ema[-1] == pytest.approx(5.0)

    def test_converges_on_constant_series(self):
        closes = np.array([100.0] * 30, dtype=float)
        ema = _rolling_ema(closes, 12)
        assert ema[-1] == pytest.approx(100.0, abs=0.01)

    def test_length_preserved(self):
        closes = make_closes(50)
        ema = _rolling_ema(closes, 12)
        assert len(ema) == 50


class TestMacd:
    def test_bullish_macd(self):
        closes = np.array([100 + i * 1.5 for i in range(50)], dtype=float)
        macd_line, signal_line = _macd(closes)
        assert macd_line > 0

    def test_bearish_macd(self):
        closes = np.array([200 - i * 1.5 for i in range(50)], dtype=float)
        macd_line, signal_line = _macd(closes)
        assert macd_line < 0

    def test_insufficient_data_returns_zeros(self):
        closes = np.array([100.0] * 10, dtype=float)
        assert _macd(closes) == (0.0, 0.0)


class TestRelativeVolume:
    def test_high_volume(self):
        volumes = np.array([1000.0] * 20 + [2000.0], dtype=float)
        assert _relative_volume(volumes) == pytest.approx(2.0)

    def test_low_volume(self):
        volumes = np.array([1000.0] * 20 + [400.0], dtype=float)
        assert _relative_volume(volumes) == pytest.approx(0.4)

    def test_insufficient_data_returns_one(self):
        volumes = np.array([500.0] * 5, dtype=float)
        assert _relative_volume(volumes) == pytest.approx(1.0)


from bot.scanner.models import MarketData, SignalResult
from bot.scanner.technical import TechnicalAnalyzer


def make_market_data(n=210, trend="up"):
    if trend == "up":
        closes = np.array([100 + i * 0.5 for i in range(n)], dtype=float)
    else:
        closes = np.array([200 - i * 0.5 for i in range(n)], dtype=float)
    volumes = np.array([1_000_000.0] * n, dtype=float)
    return MarketData(
        symbol="TEST",
        closes=closes,
        highs=closes * 1.01,
        lows=closes * 0.99,
        volumes=volumes,
        current_price=float(closes[-1]),
    )


class TestTechnicalAnalyzer:
    def setup_method(self):
        self.analyzer = TechnicalAnalyzer()

    def test_returns_signal_result(self):
        result = self.analyzer.analyze("TEST", make_market_data())
        assert isinstance(result, SignalResult)
        assert result.analyzer_name == "technical"

    def test_score_in_range(self):
        result = self.analyzer.analyze("TEST", make_market_data())
        assert 0.0 <= result.score <= 1.0

    def test_bullish_trend_scores_above_half(self):
        result = self.analyzer.analyze("TEST", make_market_data(trend="up"))
        assert result.score > 0.5

    def test_bearish_trend_scores_below_half(self):
        result = self.analyzer.analyze("TEST", make_market_data(trend="down"))
        assert result.score < 0.5

    def test_all_signal_keys_present(self):
        result = self.analyzer.analyze("TEST", make_market_data())
        for key in ["rsi", "bollinger", "sma_cross", "sma200_trend", "macd", "volume_relative"]:
            assert key in result.signals

    def test_metadata_contains_indicator_values(self):
        result = self.analyzer.analyze("TEST", make_market_data())
        for key in ["rsi", "sma20", "sma50", "sma200", "bb_low", "bb_high"]:
            assert key in result.metadata
        assert 0 <= result.metadata["rsi"] <= 100
