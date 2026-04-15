# Scanner Module — Design Spec

> Date : 2026-04-15
> Statut : Validé

## Contexte

Le scanner est le module de détection des opportunités de trading. Il tourne pre-market (9h20 ET) et toutes les heures pendant le marché via GitHub Actions. Il produit des `ScanResult` consommés par l'Executor.

Contraintes :
- Données Alpaca free tier (IEX, delayed)
- Scoring 100% déterministe (pas de LLM pour l'instant)
- Interface extensible pour brancher un `ClaudeAnalyzer` ultérieurement
- Zéro coût opérationnel

## Architecture

### Structure des fichiers

```
bot/scanner/
├── __init__.py
├── scanner.py          # Orchestrateur principal
├── candidates.py       # Sélection de l'univers (watchlist + Finviz)
├── models.py           # Dataclasses : SignalResult, ScanResult, Candidate, MarketData
├── base.py             # ABC Analyzer
├── technical.py        # TechnicalAnalyzer (RSI, Bollinger, SMA, MACD, volume)
├── news.py             # NewsAnalyzer (RSS Yahoo/Finviz/MarketWatch + keywords)
└── aggregator.py       # Agrège les SignalResult → score final + décision
```

### Flux d'exécution

```
candidates.py → [symbol1, symbol2, ...]
      ↓
scanner.py → pour chaque symbol :
      ├── TechnicalAnalyzer.analyze(symbol, market_data) → SignalResult
      ├── NewsAnalyzer.analyze(symbol, market_data)      → SignalResult
      └── aggregator.aggregate([...])                    → ScanResult
```

## Interface Analyzer (base.py)

```python
class Analyzer(ABC):
    @abstractmethod
    def analyze(self, symbol: str, market_data: MarketData) -> SignalResult:
        ...
```

`ClaudeAnalyzer` implémentera cette même interface — zéro changement dans `scanner.py`.

## Modèles de données (models.py)

```python
@dataclass
class MarketData:
    symbol: str
    bars: pd.DataFrame      # OHLCV 50 jours
    current_price: float
    volume_avg_20d: float

@dataclass
class SignalResult:
    analyzer_name: str
    score: float            # 0.0 à 1.0
    signals: dict           # str → float, détail des sous-signaux
    metadata: dict          # infos contextuelles loggables

@dataclass
class ScanResult:
    symbol: str
    decision: Literal["BUY", "SKIP"]
    score: float            # score agrégé final
    signal_results: list[SignalResult]
    timestamp: datetime
```

## TechnicalAnalyzer (technical.py)

Données : OHLCV 50 jours via Alpaca historical bars (free tier).
Implémentation : numpy uniquement (pas de pandas-ta).

| Indicateur | Signal +1 | Signal -1 | Signal 0 |
|-----------|-----------|-----------|----------|
| RSI(14) | < 35 | > 65 | 35–65 |
| Bollinger(20) | prix < bande basse | prix > bande haute | dans la bande |
| SMA cross | SMA20 > SMA50 | SMA20 < SMA50 | — |
| Tendance long | prix > SMA200 | prix < SMA200 | — |
| MACD | MACD > signal line | MACD < signal line | — |
| Volume relatif | > 1.5x moyenne 20j | < 0.5x moyenne 20j | sinon |

Score technique = somme pondérée normalisée → 0.0 à 1.0.
Poids configurables dans `TradingConfig`.

## NewsAnalyzer (news.py)

**Sources RSS (gratuites) :**
- `https://feeds.finance.yahoo.com/rss/2.0/headline?s={symbol}`
- `https://finviz.com/rss.ashx?t={symbol}`
- `https://feeds.marketwatch.com/marketwatch/realtimeheadlines/`

Fenêtre : articles des 24 dernières heures uniquement.

**Scoring :**
- Score par titre = (positive_hits - negative_hits) / max(total_hits, 1), clampé -1 à +1
- Score final = moyenne des scores articles, normalisée 0.0 à 1.0
- Bonus volume : > 5 articles récents → +0.1
- Timeout 5s par source, échec silencieux (score neutre 0.5 si toutes sources KO)

**Keywords :**
- Positifs : beat, surge, rally, upgrade, profit, growth, buy, bullish, record, breakout...
- Négatifs : miss, drop, downgrade, loss, warning, bearish, sell, cut, recall, fraud...

## Aggregator (aggregator.py)

```python
WEIGHTS = {
    "technical": 0.65,
    "news":      0.35,
    # futur : "claude": X.XX
}
```

Score final = somme pondérée des `SignalResult.score`.

**Règle de décision :**

| Condition | Décision |
|-----------|----------|
| score >= `confidence_threshold` ET ≥ 2 analyzers avec score > 0.5 | `BUY` |
| Sinon | `SKIP` |

La règle de concordance évite qu'un seul analyzer très fort force un trade malgré l'autre neutre.

## Sélection des candidats (candidates.py)

1. **Watchlist fixe** dans `TradingConfig` (30 large caps liquides par défaut)
2. **Finviz screener** (scraping HTML) : top gainers J-1, filtre volume > 500k
3. Déduplication + cap à `max_candidates` (défaut : 40)
4. Fallback : watchlist fixe si Finviz indisponible

## Tests

| Fichier | Périmètre |
|---------|-----------|
| `tests/test_technical.py` | Chaque indicateur avec OHLCV synthétique (numpy) |
| `tests/test_news.py` | Scoring keywords, parsing RSS mocké |
| `tests/test_aggregator.py` | Pondération, concordance, cas limites |
| `tests/test_scanner.py` | Intégration complète avec Alpaca mocké |

`candidates.py` non testé unitairement (dépend du réseau).

## Extensibilité LLM

Pour brancher Claude ultérieurement :
1. Créer `bot/scanner/claude_analyzer.py` implémentant `Analyzer`
2. Ajouter `"claude"` dans les weights de l'aggregator
3. Ajuster le seuil de concordance si > 2 analyzers

Aucune modification de `scanner.py`, `aggregator.py` ou des autres analyzers.
