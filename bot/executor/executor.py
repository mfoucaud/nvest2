from datetime import datetime, timezone
from bot.scanner.models import ScanResult
from bot.config import BotConfig
from bot.state.base import StateStore
from bot.fees.calculator import calculate_fee
from .models import ExecutionResult, Position
from .risk import RiskChecker
from .alpaca_client import AlpacaClient


def _default_portfolio(config: BotConfig) -> dict:
    return {
        "capital_available": config.trading.capital_initial,
        "fees_total": 0.0,
        "positions_count": 0,
    }


def _position_to_dict(p: Position) -> dict:
    return {
        "symbol": p.symbol,
        "qty": p.qty,
        "buy_price": p.buy_price,
        "stop_price": p.stop_price,
        "ladder_order_ids": p.ladder_order_ids,
        "stop_order_id": p.stop_order_id,
        "entry_time": p.entry_time.isoformat(),
        "score": p.score,
        "signal_details": p.signal_details,
    }


def run_execution(
    scan_results: list,
    config: BotConfig,
    state_store: StateStore,
    alpaca: AlpacaClient,
) -> list:
    """
    Exécute les ordres pour chaque ScanResult BUY.

    Args:
        scan_results: liste de ScanResult du scanner
        config: BotConfig instance
        state_store: StateStore pour persistance
        alpaca: AlpacaClient pour les ordres

    Returns:
        list[ExecutionResult] — executed, skipped ou failed
    """
    checker = RiskChecker()
    results = []

    buy_signals = sorted(
        [r for r in scan_results if r.decision == "BUY"],
        key=lambda r: r.score,
        reverse=True,
    )

    for signal in buy_signals:
        symbol = signal.symbol
        try:
            positions = dict(state_store.read_state())
            portfolio = state_store.read_portfolio() or _default_portfolio(config)

            buy_price = alpaca.get_latest_price(symbol)
            ok, reason, qty = checker.check(portfolio, positions, config.trading, buy_price)

            if not ok:
                results.append(ExecutionResult(
                    symbol=symbol, status="skipped", reason=reason, position=None
                ))
                continue

            # Ordre d'achat marché
            alpaca.market_buy(symbol, qty)

            # Ordres ladder (seulement si qty >= 3)
            # Si qty < 3 (ex: action > 66$), ladder_ids reste vide → position couverte par stop uniquement.
            ladder_qty = qty // 3
            ladder_ids = []
            if ladder_qty > 0:
                l1 = alpaca.place_limit_sell(symbol, ladder_qty, round(buy_price * 1.05, 2))
                l2 = alpaca.place_limit_sell(symbol, ladder_qty, round(buy_price * 1.10, 2))
                l3 = alpaca.place_limit_sell(symbol, ladder_qty, round(buy_price * 1.15, 2))
                ladder_ids = [l1.order_id, l2.order_id, l3.order_id]

            # Stop loss initial
            stop_price = round(buy_price * (1 - config.trading.initial_stop_pct), 2)
            stop_ref = alpaca.place_stop_sell(symbol, qty, stop_price)

            fees = calculate_fee(qty, buy_price)

            position = Position(
                symbol=symbol,
                qty=qty,
                buy_price=buy_price,
                stop_price=stop_price,
                ladder_order_ids=ladder_ids,
                stop_order_id=stop_ref.order_id,
                entry_time=datetime.now(timezone.utc),
                score=signal.score,
                signal_details={r.analyzer_name: r.signals for r in signal.signal_results},
            )

            # Mise à jour état
            positions[symbol] = _position_to_dict(position)
            portfolio["capital_available"] = portfolio.get("capital_available", 0.0) - qty * buy_price - fees
            portfolio["fees_total"] = portfolio.get("fees_total", 0.0) + fees
            portfolio["positions_count"] = len(positions)

            state_store.write_state(positions)
            state_store.write_portfolio(portfolio)
            state_store.append_trade({
                "symbol": symbol,
                "action": "BUY",
                "qty": qty,
                "price": buy_price,
                "fees": fees,
                "score": signal.score,
                "signal_details": position.signal_details,
                "timestamp": position.entry_time.isoformat(),
                "stop_price": stop_price,
                "ladder_order_ids": ladder_ids,
                "stop_order_id": stop_ref.order_id,
            })

            results.append(ExecutionResult(
                symbol=symbol,
                status="executed",
                reason="executed",
                position=position,
                fees=fees,
            ))

        except Exception as e:
            results.append(ExecutionResult(
                symbol=symbol,
                status="failed",
                reason=str(e),
                position=None,
            ))

    return results
