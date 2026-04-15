import pytest
from bot.executor.risk import RiskChecker
from bot.config import TradingConfig


def make_portfolio(capital=10000.0):
    return {"capital_available": capital, "fees_total": 0.0, "positions_count": 0}


class TestRiskChecker:
    def setup_method(self):
        self.checker = RiskChecker()
        self.config = TradingConfig()

    def test_ok_returns_true_and_qty(self):
        ok, reason, qty = self.checker.check(make_portfolio(10000.0), {}, self.config, 100.0)
        assert ok is True
        assert reason == "ok"
        assert qty == 2  # min(200, 10000) / 100 = 2

    def test_max_positions_reached(self):
        positions = {f"SYM{i}": {} for i in range(20)}
        ok, reason, qty = self.checker.check(make_portfolio(10000.0), positions, self.config, 100.0)
        assert ok is False
        assert reason == "max_positions_reached"
        assert qty == 0

    def test_insufficient_capital(self):
        ok, reason, qty = self.checker.check(make_portfolio(0.5), {}, self.config, 100.0)
        assert ok is False
        assert reason == "insufficient_capital"
        assert qty == 0

    def test_qty_too_small(self):
        # Prix 5000$ → floor(200/5000) = 0
        ok, reason, qty = self.checker.check(make_portfolio(10000.0), {}, self.config, 5000.0)
        assert ok is False
        assert reason == "qty_too_small"
        assert qty == 0

    def test_qty_capped_by_capital_available(self):
        # Seulement 50$ dispo → floor(50/10) = 5
        ok, reason, qty = self.checker.check(make_portfolio(50.0), {}, self.config, 10.0)
        assert ok is True
        assert qty == 5

    def test_qty_capped_by_max_position_size(self):
        # 10000$ dispo mais max 200$ par position → floor(200/10) = 20
        ok, reason, qty = self.checker.check(make_portfolio(10000.0), {}, self.config, 10.0)
        assert ok is True
        assert qty == 20
