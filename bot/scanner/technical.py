import numpy as np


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
