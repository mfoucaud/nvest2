from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal
import numpy as np


@dataclass
class MarketData:
    symbol: str
    closes: np.ndarray      # float64, ~210 valeurs (jours)
    highs: np.ndarray
    lows: np.ndarray
    volumes: np.ndarray
    current_price: float


@dataclass
class SignalResult:
    analyzer_name: str
    score: float            # 0.0 à 1.0
    signals: dict           # str → float, détail des sous-signaux
    metadata: dict = field(default_factory=dict)


@dataclass
class ScanResult:
    symbol: str
    decision: Literal["BUY", "SKIP"]
    score: float
    signal_results: list    # list[SignalResult]
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
