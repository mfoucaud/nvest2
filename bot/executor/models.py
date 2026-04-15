from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal


@dataclass
class OrderRef:
    order_id: str
    symbol: str
    side: Literal["buy", "sell"]
    order_type: Literal["market", "limit", "stop"]
    qty: int
    price: float        # 0.0 pour ordre marché


@dataclass
class Position:
    symbol: str
    qty: int
    buy_price: float
    stop_price: float
    ladder_order_ids: list
    stop_order_id: str
    entry_time: datetime
    score: float
    signal_details: dict = field(default_factory=dict)


@dataclass
class ExecutionResult:
    symbol: str
    status: Literal["executed", "skipped", "failed"]
    reason: str
    position: object    # Position | None
    fees: float = 0.0
