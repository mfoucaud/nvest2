from abc import ABC, abstractmethod
from typing import Any

class StateStore(ABC):
    @abstractmethod
    def read_state(self) -> dict:
        """Lit positions.json depuis le store. Retourne {} si vide."""
        ...

    @abstractmethod
    def write_state(self, state: dict) -> None:
        """Écrit positions.json dans le store."""
        ...

    @abstractmethod
    def read_trade_log(self) -> list:
        """Lit trade_log.json depuis le store. Retourne [] si vide."""
        ...

    @abstractmethod
    def append_trade(self, trade: dict) -> None:
        """Ajoute une entrée à trade_log.json."""
        ...

    @abstractmethod
    def read_portfolio(self) -> dict:
        """Lit portfolio.json depuis le store. Retourne {} si vide."""
        ...

    @abstractmethod
    def write_portfolio(self, portfolio: dict) -> None:
        """Écrit portfolio.json dans le store."""
        ...
