import requests
import numpy as np
from .models import MarketData, ScanResult
from .technical import TechnicalAnalyzer
from .news import NewsAnalyzer
from .aggregator import aggregate
from .candidates import get_candidates


def _fetch_market_data(symbol: str, api_key: str, api_secret: str, base_url: str) -> MarketData:
    headers = {
        "APCA-API-KEY-ID": api_key,
        "APCA-API-SECRET-KEY": api_secret,
    }
    url = "https://data.alpaca.markets/v2/stocks/{}/bars".format(symbol)
    params = {"timeframe": "1Day", "limit": 210, "feed": "iex"}
    resp = requests.get(url, headers=headers, params=params, timeout=10)
    resp.raise_for_status()
    bars = resp.json().get("bars", [])

    closes = np.array([b["c"] for b in bars], dtype=float)
    highs = np.array([b["h"] for b in bars], dtype=float)
    lows = np.array([b["l"] for b in bars], dtype=float)
    volumes = np.array([b["v"] for b in bars], dtype=float)
    current_price = float(closes[-1]) if len(closes) > 0 else 0.0

    return MarketData(
        symbol=symbol,
        closes=closes,
        highs=highs,
        lows=lows,
        volumes=volumes,
        current_price=current_price,
    )


def run_scan(config, extra_symbols: list = None) -> list:
    """
    Lance un scan complet sur tous les candidats.

    Args:
        config: BotConfig instance
        extra_symbols: symboles supplémentaires à analyser

    Returns:
        list[ScanResult] triée par score décroissant
    """
    technical = TechnicalAnalyzer()
    news = NewsAnalyzer()
    candidates = get_candidates(extra_symbols)
    results = []

    for symbol in candidates:
        try:
            market_data = _fetch_market_data(
                symbol,
                config.alpaca.api_key,
                config.alpaca.api_secret,
                config.alpaca.base_url,
            )
            if len(market_data.closes) < 20:
                continue
            signal_results = [
                technical.analyze(symbol, market_data),
                news.analyze(symbol, market_data),
            ]
            result = aggregate(symbol, signal_results, config.trading.confidence_threshold)
            results.append(result)
        except Exception:
            continue

    return sorted(results, key=lambda r: r.score, reverse=True)
