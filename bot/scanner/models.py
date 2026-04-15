from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal


@dataclass
class SignalResult:
    analyzer_name: str
    score: float            # 0.0 to 1.0
    signals: dict           # str → float, signal details
    metadata: dict = field(default_factory=dict)


@dataclass
class ScanResult:
    symbol: str
    decision: Literal["BUY", "SKIP"]
    score: float
    signal_results: list
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
