"""Orchestrateur principal : scanner → executor → log."""
import logging
from datetime import datetime, timezone

from bot.config import BotConfig
from bot.executor import run_execution, AlpacaClient
from bot.executor.models import ExecutionResult
from bot.scanner import run_scan
from bot.state.gist_store import GistStateStore

logger = logging.getLogger(__name__)


def run_bot(config: BotConfig, extra_symbols: list | None = None) -> list[ExecutionResult]:
    """
    Exécute un cycle complet : scan → risk check → ordres → persistance.

    Args:
        config: BotConfig chargée depuis l'environnement ou les valeurs par défaut.
        extra_symbols: symboles supplémentaires à scanner en plus de la watchlist.

    Returns:
        Liste des ExecutionResult (executed / skipped / failed).
    """
    alpaca = AlpacaClient(
        api_key=config.alpaca.api_key,
        api_secret=config.alpaca.api_secret,
        base_url=config.alpaca.base_url,
    )
    state_store = GistStateStore(
        gist_id=config.gist.gist_id,
        token=config.gist.token,
    )

    logger.info("Démarrage du scan — %s", datetime.now(timezone.utc).isoformat())
    scan_results = run_scan(config, extra_symbols=extra_symbols)
    buys = [r for r in scan_results if r.decision == "BUY"]
    logger.info("Scan terminé : %d candidats, %d BUY", len(scan_results), len(buys))

    results = run_execution(scan_results, config, state_store, alpaca)

    executed = [r for r in results if r.status == "executed"]
    skipped  = [r for r in results if r.status == "skipped"]
    failed   = [r for r in results if r.status == "failed"]

    logger.info(
        "Execution : %d exécutés, %d skippés, %d échoués",
        len(executed), len(skipped), len(failed),
    )
    for r in executed:
        logger.info("  ✓ %s  qty=%d  fees=%.2f$", r.symbol, r.position.qty, r.fees)
    for r in failed:
        logger.warning("  ✗ %s  raison=%s", r.symbol, r.reason)

    return results
