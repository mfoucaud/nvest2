import numpy as np
from .base import Analyzer
from .models import MarketData, SignalResult


def _rsi(closes: np.ndarray, period: int = 14) -> float:
    if len(closes) < period + 1:
        return 50.0
    deltas = np.diff(closes[-(period + 1):])
    gains = np.where(deltas > 0, deltas, 0.0)
    losses = np.where(deltas < 0, -deltas, 0.0)
    avg_gain = float(gains.mean())
    avg_loss = float(losses.mean())
    if avg_gain == 0 and avg_loss == 0:
        return 50.0
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100.0 - (100.0 / (1.0 + rs))


def _sma(closes: np.ndarray, period: int) -> float:
    if len(closes) < period:
        return float(closes[-1])
    return float(closes[-period:].mean())


def _rolling_ema(values: np.ndarray, period: int) -> np.ndarray:
    k = 2.0 / (period + 1)
    ema = np.empty(len(values), dtype=float)
    ema[0] = float(values[0])
    for i in range(1, len(values)):
        ema[i] = float(values[i]) * k + ema[i - 1] * (1 - k)
    return ema


def _bollinger(closes: np.ndarray, period: int = 20) -> tuple:
    if len(closes) < period:
        p = float(closes[-1])
        return p * 0.95, p, p * 1.05
    window = closes[-period:].astype(float)
    mid = float(window.mean())
    std = float(window.std())
    return mid - 2 * std, mid, mid + 2 * std


def _macd(closes: np.ndarray) -> tuple:
    """Retourne (macd_line, signal_line) pour la barre la plus récente."""
    if len(closes) < 35:
        return 0.0, 0.0
    ema12 = _rolling_ema(closes, 12)
    ema26 = _rolling_ema(closes, 26)
    macd_series = ema12 - ema26
    signal_series = _rolling_ema(macd_series, 9)
    return float(macd_series[-1]), float(signal_series[-1])


def _relative_volume(volumes: np.ndarray, period: int = 20) -> float:
    if len(volumes) < period + 1:
        return 1.0
    avg = float(volumes[-(period + 1):-1].mean())
    if avg == 0:
        return 1.0
    return float(volumes[-1]) / avg


_SIGNAL_WEIGHTS = {
    "rsi": 0.20,
    "bollinger": 0.20,
    "sma_cross": 0.20,
    "sma200_trend": 0.15,
    "macd": 0.15,
    "volume_relative": 0.10,
}


class TechnicalAnalyzer(Analyzer):
    def analyze(self, symbol: str, market_data: MarketData) -> SignalResult:
        closes = market_data.closes
        volumes = market_data.volumes
        price = market_data.current_price
        signals = {}

        rsi_val = _rsi(closes)
        signals["rsi"] = 1.0 if rsi_val < 35 else (-1.0 if rsi_val > 65 else 0.0)

        bb_low, _, bb_high = _bollinger(closes)
        signals["bollinger"] = 1.0 if price < bb_low else (-1.0 if price > bb_high else 0.0)

        sma20 = _sma(closes, 20)
        sma50 = _sma(closes, 50)
        signals["sma_cross"] = 1.0 if sma20 > sma50 else -1.0

        sma200 = _sma(closes, 200)
        signals["sma200_trend"] = 1.0 if price > sma200 else -1.0

        macd_line, signal_line = _macd(closes)
        signals["macd"] = 1.0 if macd_line > signal_line else -1.0

        rel_vol = _relative_volume(volumes)
        signals["volume_relative"] = 1.0 if rel_vol > 1.5 else (-1.0 if rel_vol < 0.5 else 0.0)

        raw = sum(signals[k] * _SIGNAL_WEIGHTS[k] for k in _SIGNAL_WEIGHTS)
        score = (raw + 1.0) / 2.0

        return SignalResult(
            analyzer_name="technical",
            score=round(score, 4),
            signals=signals,
            metadata={
                "rsi": round(rsi_val, 2),
                "sma20": round(sma20, 2),
                "sma50": round(sma50, 2),
                "sma200": round(sma200, 2),
                "bb_low": round(bb_low, 2),
                "bb_high": round(bb_high, 2),
                "macd": round(macd_line, 4),
                "macd_signal": round(signal_line, 4),
                "rel_volume": round(rel_vol, 2),
            },
        )
