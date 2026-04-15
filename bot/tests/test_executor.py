import pytest
from unittest.mock import MagicMock
from datetime import datetime, timezone
from bot.executor.executor import run_execution
from bot.executor.models import ExecutionResult, OrderRef
from bot.scanner.models import ScanResult, SignalResult
from bot.config import BotConfig


def make_scan_result(symbol="AAPL", decision="BUY", score=0.8):
    return ScanResult(
        symbol=symbol,
        decision=decision,
        score=score,
        signal_results=[
            SignalResult(analyzer_name="technical", score=0.85, signals={"rsi": 1.0}),
            SignalResult(analyzer_name="news", score=0.75, signals={"sentiment": 0.5}),
        ],
        timestamp=datetime.now(timezone.utc),
    )


def make_mock_alpaca(price=150.0):
    alpaca = MagicMock()
    alpaca.get_latest_price.return_value = price
    alpaca.market_buy.return_value = OrderRef("buy-1", "AAPL", "buy", "market", 1, 0.0)
    alpaca.place_limit_sell.side_effect = [
        OrderRef("l1", "AAPL", "sell", "limit", 0, 0.0),
        OrderRef("l2", "AAPL", "sell", "limit", 0, 0.0),
        OrderRef("l3", "AAPL", "sell", "limit", 0, 0.0),
    ]
    alpaca.place_stop_sell.return_value = OrderRef("stop-1", "AAPL", "sell", "stop", 1, 142.5)
    return alpaca


def make_mock_store(portfolio=None, positions=None):
    store = MagicMock()
    store.read_portfolio.return_value = portfolio or {
        "capital_available": 10000.0, "fees_total": 0.0, "positions_count": 0
    }
    store.read_state.return_value = positions or {}
    return store


class TestRunExecution:
    def setup_method(self):
        self.config = BotConfig()

    def test_executes_buy_signal(self):
        results = run_execution(
            [make_scan_result("AAPL", "BUY", 0.8)],
            self.config,
            make_mock_store(),
            make_mock_alpaca(price=150.0),
        )
        assert len(results) == 1
        assert results[0].status == "executed"
        assert results[0].symbol == "AAPL"

    def test_ignores_skip_signals(self):
        results = run_execution(
            [make_scan_result("AAPL", "SKIP", 0.5)],
            self.config,
            make_mock_store(),
            make_mock_alpaca(),
        )
        assert results == []

    def test_skips_on_risk_limit(self):
        positions = {f"SYM{i}": {} for i in range(20)}
        results = run_execution(
            [make_scan_result("AAPL", "BUY", 0.8)],
            self.config,
            make_mock_store(positions=positions),
            make_mock_alpaca(),
        )
        assert results[0].status == "skipped"
        assert results[0].reason == "max_positions_reached"

    def test_fails_on_api_error(self):
        alpaca = make_mock_alpaca()
        alpaca.market_buy.side_effect = Exception("API timeout")
        results = run_execution(
            [make_scan_result("AAPL", "BUY", 0.8)],
            self.config,
            make_mock_store(),
            alpaca,
        )
        assert results[0].status == "failed"
        assert "API timeout" in results[0].reason

    def test_writes_state_after_execution(self):
        store = make_mock_store()
        run_execution(
            [make_scan_result("AAPL", "BUY", 0.8)],
            self.config,
            store,
            make_mock_alpaca(price=150.0),
        )
        store.write_state.assert_called_once()
        store.write_portfolio.assert_called_once()
        store.append_trade.assert_called_once()

    def test_result_fees_are_positive(self):
        results = run_execution(
            [make_scan_result("AAPL", "BUY", 0.8)],
            self.config,
            make_mock_store(),
            make_mock_alpaca(price=150.0),
        )
        assert results[0].fees > 0

    def test_sorted_by_score_desc(self):
        signals = [
            make_scan_result("MSFT", "BUY", 0.76),
            make_scan_result("AAPL", "BUY", 0.92),
            make_scan_result("NVDA", "BUY", 0.85),
        ]
        alpaca = make_mock_alpaca(price=100.0)
        run_execution(signals, self.config, make_mock_store(), alpaca)
        calls = [c[0][0] for c in alpaca.market_buy.call_args_list]
        assert calls == ["AAPL", "NVDA", "MSFT"]
