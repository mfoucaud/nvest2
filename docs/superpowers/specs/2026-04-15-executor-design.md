# Executor Module — Design Spec

> Date : 2026-04-15
> Statut : Validé

## Contexte

L'executor reçoit les `ScanResult` BUY produits par le scanner, vérifie les limites de risque, place les ordres via l'API Alpaca Paper Trading, et persiste l'état dans le Gist.

## Architecture

### Structure des fichiers

```
bot/executor/
├── __init__.py
├── models.py           # ExecutionResult, Position, OrderRef
├── risk.py             # RiskChecker : vérifie capital dispo + nb positions
├── alpaca_client.py    # AlpacaClient : wraps API Alpaca (market, limit, stop, cancel)
└── executor.py         # Orchestrateur : run_execution(scan_results, config, state_store, alpaca)

bot/tests/
├── test_risk.py
├── test_alpaca_client.py
└── test_executor.py
```

### Flux d'exécution

```
run_execution(scan_results, config, state_store, alpaca)
  ↓
pour chaque ScanResult BUY, trié par score décroissant :
  1. RiskChecker.check(portfolio, positions, config) → (ok, reason, qty)
  2. alpaca.get_latest_price(symbol) → buy_price
  3. alpaca.market_buy(symbol, qty) → OrderRef
  4. alpaca.place_limit_sell(symbol, qty//3, buy_price * 1.05) → OrderRef  [ladder 1]
  5. alpaca.place_limit_sell(symbol, qty//3, buy_price * 1.10) → OrderRef  [ladder 2]
  6. alpaca.place_limit_sell(symbol, qty//3, buy_price * 1.15) → OrderRef  [ladder 3]
  7. alpaca.place_stop_sell(symbol, qty, buy_price * (1 - stop_pct)) → OrderRef
  8. calculate_fee(qty, buy_price) → fees
  9. Construit Position, met à jour portfolio
  10. state_store.write_state() + append_trade() + write_portfolio()
  → ExecutionResult
```

Exception à n'importe quelle étape → `ExecutionResult(status="failed")`, log, continue au symbole suivant.

## Modèles de données (models.py)

```python
@dataclass
class OrderRef:
    order_id: str
    symbol: str
    side: Literal["buy", "sell"]
    order_type: Literal["market", "limit", "stop"]
    qty: int
    price: float        # prix limite ou stop, 0.0 pour marché

@dataclass
class Position:
    symbol: str
    qty: int
    buy_price: float
    stop_price: float           # stop loss actuel
    ladder_order_ids: list[str] # IDs des 3 ordres limit GTC
    stop_order_id: str
    entry_time: datetime
    score: float                # score du ScanResult ayant déclenché le trade
    signal_details: dict        # copie des SignalResults pour le trade log

@dataclass
class ExecutionResult:
    symbol: str
    status: Literal["executed", "skipped", "failed"]
    reason: str                 # "risk_limit", "api_error", "executed", etc.
    position: Position | None   # None si skipped/failed
    fees: float
```

**`positions.json`** dans le Gist = `dict[symbol → Position sérialisée]`.

**`trade_log`** : chaque `ExecutionResult` exécuté est loggé avec timestamp + signal_details.

**`portfolio.json`** : `{"capital_available": float, "fees_total": float, "positions_count": int}`. Mis à jour après chaque exécution. Valeur initiale si vide : `capital_available = config.trading.capital_initial`.

## RiskChecker (risk.py)

```python
class RiskChecker:
    def check(
        self,
        portfolio: dict,
        positions: dict,
        config: TradingConfig,
        current_price: float,
    ) -> tuple[bool, str, int]:
        """Retourne (ok, reason, qty)."""
```

**Conditions de SKIP (dans l'ordre) :**

| Condition | Raison retournée |
|-----------|-----------------|
| `len(positions) >= config.max_positions` | `"max_positions_reached"` |
| `portfolio["capital_available"] < 1.0` | `"insufficient_capital"` |
| `qty < 1` (après calcul) | `"qty_too_small"` |

**Calcul de qty :**
```
position_size = min(config.max_position_size, portfolio["capital_available"])
qty = floor(position_size / current_price)
```

`config.max_position_size` = 200$ par défaut (2% de 10 000$, calculé par la property `TradingConfig.max_position_size`).

Aucun appel réseau — pure logique sur données en mémoire.

## AlpacaClient (alpaca_client.py)

Wraps l'API Alpaca Paper Trading. Lève une exception en cas d'erreur HTTP.

```python
class AlpacaClient:
    def __init__(self, api_key: str, api_secret: str, base_url: str): ...

    def get_latest_price(self, symbol: str) -> float:
        """Prix actuel via Alpaca data API (feed=iex)."""

    def market_buy(self, symbol: str, qty: int) -> OrderRef:
        """Ordre marché d'achat."""

    def place_limit_sell(self, symbol: str, qty: int, limit_price: float) -> OrderRef:
        """Ordre limit de vente GTC."""

    def place_stop_sell(self, symbol: str, qty: int, stop_price: float) -> OrderRef:
        """Ordre stop de vente (stop loss)."""

    def cancel_order(self, order_id: str) -> None:
        """Annule un ordre ouvert (utilisé aussi par le Monitor)."""
```

**Calcul des prix d'ordres (à partir de `buy_price`) :**

| Ordre | Prix | Qty |
|-------|------|-----|
| Ladder 1 | `buy_price * 1.05` | `qty // 3` |
| Ladder 2 | `buy_price * 1.10` | `qty // 3` |
| Ladder 3 | `buy_price * 1.15` | `qty // 3` |
| Stop loss | `buy_price * (1 - initial_stop_pct)` | `qty` (total) |

`initial_stop_pct` = 0.05 par défaut, configurable dans `TradingConfig`.

**Endpoints utilisés :**
- `GET https://data.alpaca.markets/v2/stocks/{symbol}/quotes/latest` — prix actuel
- `POST https://paper-api.alpaca.markets/v2/orders` — tous les ordres

## Orchestrateur (executor.py)

```python
def run_execution(
    scan_results: list[ScanResult],
    config: BotConfig,
    state_store: StateStore,
    alpaca: AlpacaClient,
) -> list[ExecutionResult]:
```

- Filtre les `ScanResult` avec `decision == "BUY"`, trie par score desc
- Pour chaque signal : risk check → ordres → fees → state
- Retourne la liste complète des `ExecutionResult` (executed + skipped + failed)

## Tests

| Fichier | Périmètre |
|---------|-----------|
| `test_risk.py` | Toutes les conditions (max positions, capital insuffisant, qty min), calcul de qty |
| `test_alpaca_client.py` | HTTP mocké via `unittest.mock.patch("requests.Session")`, construction des OrderRef |
| `test_executor.py` | AlpacaClient + StateStore mockés, flux BUY complet, skip risk, fail API |

## Ajout à TradingConfig

Ajouter dans `bot/config.py` → `TradingConfig` :

```python
initial_stop_pct: float = 0.05     # Stop loss initial à -5% du prix d'achat
```

## Extensibilité

`AlpacaClient` expose `cancel_order()` — le Monitor l'utilisera pour le kill switch (annulation du ladder quand le stop est filled). Aucune duplication de code HTTP.
