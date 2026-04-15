import math
from bot.config import TradingConfig


class RiskChecker:
    def check(
        self,
        portfolio: dict,
        positions: dict,
        config: TradingConfig,
        current_price: float,
    ) -> tuple:
        """
        Retourne (ok: bool, reason: str, qty: int).
        ok=False → ne pas trader ce symbole.
        """
        if len(positions) >= config.max_positions:
            return False, "max_positions_reached", 0

        capital = portfolio.get("capital_available", 0.0)
        if capital < 1.0:
            return False, "insufficient_capital", 0

        position_size = min(config.max_position_size, capital)
        qty = math.floor(position_size / current_price)

        if qty < 1:
            return False, "qty_too_small", 0

        return True, "ok", qty
