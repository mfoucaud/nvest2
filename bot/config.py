"""Configuration centralisée du trading bot."""
import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class TradingConfig:
    """Paramètres de trading."""
    # Capital
    capital_initial: float = 10_000.0
    max_position_pct: float = 0.02        # 2% du capital par position
    max_positions: int = 20

    # Seuil de confiance pour déclencher un trade (0.0 à 1.0)
    confidence_threshold: float = 0.75

    # Trailing stop
    trailing_activation_pct: float = 0.10  # Activer le trailing à +10%
    trailing_stop_pct: float = 0.05        # Stop loss à -5% du pic
    trailing_step_pct: float = 0.05        # Remonter le stop tous les +5%

    # Stop loss initial (avant activation du trailing)
    initial_stop_pct: float = 0.05        # Stop initial à -5% du prix d'achat

    @property
    def max_position_size(self) -> float:
        """Taille max en dollars par position."""
        return self.capital_initial * self.max_position_pct


@dataclass
class AlpacaConfig:
    """Configuration Alpaca API."""
    api_key: str = ""
    api_secret: str = ""
    base_url: str = "https://paper-api.alpaca.markets/v2"

    @classmethod
    def from_env(cls) -> "AlpacaConfig":
        return cls(
            api_key=os.environ["ALPACA_API_KEY"],
            api_secret=os.environ["ALPACA_API_SECRET"],
            base_url=os.environ.get("ALPACA_BASE_URL", "https://paper-api.alpaca.markets/v2"),
        )


@dataclass
class GistConfig:
    """Configuration GitHub Gist pour le state store."""
    gist_id: str = ""
    token: str = ""

    @classmethod
    def from_env(cls) -> "GistConfig":
        return cls(
            gist_id=os.environ["GIST_ID"],
            token=os.environ["GITHUB_TOKEN"],
        )


@dataclass
class IBKRFeeConfig:
    """Paramètres de simulation des frais IBKR."""
    fee_per_share: float = 0.005
    min_fee: float = 1.0
    max_fee_pct: float = 0.01   # 1% de la valeur du trade


@dataclass
class BotConfig:
    """Configuration globale du bot."""
    trading: TradingConfig = field(default_factory=TradingConfig)
    alpaca: AlpacaConfig = field(default_factory=AlpacaConfig)
    gist: GistConfig = field(default_factory=GistConfig)
    fees: IBKRFeeConfig = field(default_factory=IBKRFeeConfig)

    @classmethod
    def from_env(cls) -> "BotConfig":
        """Crée la config complète depuis les variables d'environnement."""
        return cls(
            alpaca=AlpacaConfig.from_env(),
            gist=GistConfig.from_env(),
        )


# Instance par défaut (valeurs hardcodées, sans env vars)
DEFAULT_CONFIG = BotConfig()
