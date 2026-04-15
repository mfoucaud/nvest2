"""Point d'entrée : python -m bot"""
import logging
import sys

from bot.config import BotConfig
from bot.runner import run_bot

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)


def main() -> int:
    config = BotConfig.from_env()
    results = run_bot(config)
    failed = [r for r in results if r.status == "failed"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
