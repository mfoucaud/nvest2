from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal


@dataclass
class SignalResult:
    analyzer_name: str
    score: float
    signals: dict = field(default_factory=dict)


@dataclass
class ScanResult:
    symbol: str
    decision: Literal["BUY", "SKIP", "SELL"]
    score: float
    signal_results: list
    timestamp: datetime
