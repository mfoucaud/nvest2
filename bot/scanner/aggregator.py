from datetime import datetime, timezone
from .models import SignalResult, ScanResult


_WEIGHTS = {
    "technical": 0.65,
    "news": 0.35,
}


def aggregate(symbol: str, signal_results: list, confidence_threshold: float = 0.75) -> ScanResult:
    if not signal_results:
        return ScanResult(
            symbol=symbol,
            decision="SKIP",
            score=0.0,
            signal_results=[],
            timestamp=datetime.now(timezone.utc),
        )

    weighted_sum = 0.0
    total_weight = 0.0
    for r in signal_results:
        w = _WEIGHTS.get(r.analyzer_name, 0.0)
        weighted_sum += r.score * w
        total_weight += w

    score = weighted_sum / total_weight if total_weight > 0 else 0.0
    concordant = sum(1 for r in signal_results if r.score > 0.5)
    decision = "BUY" if score >= confidence_threshold and concordant >= 2 else "SKIP"

    return ScanResult(
        symbol=symbol,
        decision=decision,
        score=round(score, 4),
        signal_results=signal_results,
        timestamp=datetime.now(timezone.utc),
    )
