# Trading Bot — Plan de taches

> Derniere mise a jour : 2026-04-12

## Phase 1 — Fondations

- [ ] **1.1** Setup repo (structure dossiers, .gitignore, requirements.txt/pyproject.toml)
- [ ] **1.2** State Manager — abstraction `StateStore` + implémentation Gist privé (`read_state`, `write_state`, `append_trade`)
- [ ] **1.3** Créer le Gist privé initial avec les 3 fichiers JSON (positions, trade_log, portfolio)
- [ ] **1.4** Fee Simulator — module de calcul frais IBKR (0.005$/action, min 1$, max 1%)
- [ ] **1.5** Config — fichier de paramètres centralisé (capital, max position %, max positions, seuil confiance, intervalles trailing)

## Phase 2 — Monitor (poll 5 min)

- [ ] **2.1** Abstraction `MarketDataProvider` (interface poll, préparée pour WebSocket)
- [ ] **2.2** Implémentation Alpaca REST pour `MarketDataProvider` (prix actuel, positions, ordres)
- [ ] **2.3** Logique trailing stop adaptée au poll (vérif +10% activation, +5% remontée, ajustement stop)
- [ ] **2.4** Kill switch — détection stop filled + annulation ladder par ID
- [ ] **2.5** Intégration State Manager — lecture état, exécution logique, écriture nouvel état
- [ ] **2.6** Tests unitaires Monitor (scénarios : trailing activation, remontée, kill switch, pas de changement)

## Phase 3 — Scanner (Claude)

- [ ] **3.1** Fetch top movers pre-market via Alpaca API
- [ ] **3.2** Calcul indicateurs techniques (RSI, Bollinger, moyennes mobiles) à partir des données OHLCV
- [ ] **3.3** Fetch actualités financières (Yahoo Finance, Finviz, MarketWatch)
- [ ] **3.4** Fetch sentiment Twitter/X
- [ ] **3.5** Prompt Claude — template d'analyse avec données techniques + news + sentiment → score de confiance JSON
- [ ] **3.6** Validation des règles de risque (max 2%, max 20 positions, capital dispo)
- [ ] **3.7** Tests unitaires Scanner (mock Claude, mock data sources)

## Phase 4 — Executor

- [ ] **4.1** Placement ordre marché via Alpaca API + attente fill
- [ ] **4.2** Placement ordres ladder (limit, GTC) + stockage IDs
- [ ] **4.3** Placement stop loss initial (floor)
- [ ] **4.4** Calcul et enregistrement frais IBKR sur chaque ordre
- [ ] **4.5** Écriture trade log avec signaux détaillés (score, sources, indicateurs)
- [ ] **4.6** Tests unitaires Executor (mock Alpaca API)

## Phase 5 — GitHub Actions

- [ ] **5.1** Workflow monitor — cron toutes les 5 min pendant heures marché US
- [ ] **5.2** Workflow scanner pre-market — cron 13h20 UTC (9h20 ET)
- [ ] **5.3** Workflow scanner horaire — cron toutes les heures 13h30-19h30 UTC
- [ ] **5.4** Secrets GitHub — ALPACA_KEY, ALPACA_SECRET, ANTHROPIC_API_KEY, GITHUB_TOKEN
- [ ] **5.5** Test dry-run complet sur un workflow dispatch manuel

## Phase 6 — Dashboard (Next.js / Vercel)

- [ ] **6.1** Init projet Next.js + deploy Vercel
- [ ] **6.2** API route — lecture Gist GitHub (positions, trade_log, portfolio)
- [ ] **6.3** Page positions ouvertes (prix actuel, P&L latent, stop actif, trailing state)
- [ ] **6.4** Page historique trades (signaux détaillés, score confiance, résultat, frais)
- [ ] **6.5** Page performance (P&L cumulé, win rate, frais totaux, courbe equity)
- [ ] **6.6** Auto-refresh périodique

## Phase 7 — Validation & tuning

- [ ] **7.1** Run paper trading complet sur 1 journée — vérif end-to-end
- [ ] **7.2** Ajuster le seuil de confiance selon les premiers résultats
- [ ] **7.3** Vérifier le budget GitHub Actions réel vs estimé
- [ ] **7.4** Documenter les décisions et ajustements dans le trade log
