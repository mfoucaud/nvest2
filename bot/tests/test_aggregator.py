import pytest
from bot.scanner.aggregator import aggregate
from bot.scanner.models import SignalResult, ScanResult


def make_signal(name, score):
    return SignalResult(analyzer_name=name, score=score, signals={})


class TestAggregate:
    def test_returns_scan_result(self):
        signals = [make_signal("technical", 0.8), make_signal("news", 0.8)]
        result = aggregate("AAPL", signals)
        assert isinstance(result, ScanResult)
        assert result.symbol == "AAPL"

    def test_buy_when_both_high(self):
        signals = [make_signal("technical", 0.9), make_signal("news", 0.9)]
        result = aggregate("AAPL", signals, confidence_threshold=0.75)
        assert result.decision == "BUY"

    def test_skip_when_score_below_threshold(self):
        signals = [make_signal("technical", 0.6), make_signal("news", 0.6)]
        result = aggregate("AAPL", signals, confidence_threshold=0.75)
        assert result.decision == "SKIP"

    def test_skip_when_only_one_concordant(self):
        signals = [make_signal("technical", 0.95), make_signal("news", 0.3)]
        result = aggregate("AAPL", signals, confidence_threshold=0.75)
        assert result.decision == "SKIP"

    def test_weighted_score(self):
        signals = [make_signal("technical", 1.0), make_signal("news", 0.0)]
        result = aggregate("AAPL", signals)
        assert result.score == pytest.approx(0.65, abs=0.01)

    def test_empty_signals_returns_skip(self):
        result = aggregate("AAPL", [])
        assert result.decision == "SKIP"
        assert result.score == 0.0

    def test_score_in_range(self):
        signals = [make_signal("technical", 0.7), make_signal("news", 0.6)]
        result = aggregate("AAPL", signals)
        assert 0.0 <= result.score <= 1.0

    def test_signal_results_preserved(self):
        signals = [make_signal("technical", 0.8), make_signal("news", 0.7)]
        result = aggregate("AAPL", signals)
        assert len(result.signal_results) == 2
