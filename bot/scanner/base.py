from abc import ABC, abstractmethod
from .models import MarketData, SignalResult


class Analyzer(ABC):
    @abstractmethod
    def analyze(self, symbol: str, market_data: MarketData) -> SignalResult:
        ...
