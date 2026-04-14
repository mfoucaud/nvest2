# Trading Bot Alpaca — Design Spec

> Date : 2026-04-12
> Statut : Validé (brainstorm)

## Vue d'ensemble

Bot de trading papier Alpaca autonome qui combine analyse technique, sentiment d'actualité et exécution sécurisée avec trailing stop. Hébergé sur GitHub Actions (cron), dashboard sur Vercel.

## Architecture

```
┌─────────────────────────────────────────────────┐
│              GitHub Actions (Cron)               │
│                                                  │
│  ┌──────────────┐     ┌───────────────────────┐  │
│  │  Monitor     │     │  Scanner (Claude)      │  │
│  │  (5 min)     │     │  (pre-market + 1h)     │  │
│  │              │     │                         │  │
│  │ - Check pos  │     │ - Alpaca data (OHLCV)  │  │
│  │ - Adj stops  │     │ - Indicateurs tech     │  │
│  │ - Trailing   │     │ - Twitter sentiment    │  │
│  │ - Kill switch│     │ - News financières     │  │
│  └──────┬───────┘     │ - Score de confiance   │  │
│         │             │ - Décision trade       │  │
│         │             └──────────┬──────────────┘  │
│         │                        │                 │
│         ▼                        ▼                 │
│  ┌─────────────────────────────────────────────┐  │
│  │         Alpaca API (Paper Trading)           │  │
│  │   Ordres / Positions / Données marché        │  │
│  └─────────────────────────────────────────────┘  │
│         │                        │                 │
│         ▼                        ▼                 │
│  ┌─────────────────────────────────────────────┐  │
│  │     GitHub Gist (State + Trade Log)          │  │
│  │  - positions.json                            │  │
│  │  - trade_log.json (signaux + décisions)      │  │
│  │  - portfolio.json (P&L, frais simulés)       │  │
│  └──────────────────────┬──────────────────────┘  │
└─────────────────────────┼──────────────────────────┘
                          │
                          ▼
              ┌───────────────────────┐
              │  Vercel (Next.js)     │
              │  Dashboard            │
              │                       │
              │ - Positions ouvertes  │
              │ - Historique trades   │
              │ - Signaux & scores    │
              │ - P&L + frais IBKR   │
              │ - Performance globale │
              └───────────────────────┘
```

## Modules

### 1. Monitor (Python)
- Exécuté toutes les 5 min via GitHub Actions cron
- Lit l'état depuis le Gist (positions ouvertes, stops actifs, ladder IDs)
- Pour chaque position :
  - Récupère le prix actuel via Alpaca API
  - Vérifie si le stop a été filled → kill switch (annule ladder par ID)
  - Vérifie si le trailing doit être activé (+10% depuis achat)
  - Vérifie si le trailing doit être remonté (+5% depuis dernier pic)
  - Ajuste le stop si nécessaire
- Écrit le nouvel état dans le Gist
- Pas d'appel à Claude — run rapide (~30 sec)

### 2. Scanner (Claude Code CLI)
- Exécuté pre-market (9h20 ET) + toutes les heures pendant le marché
- Étapes :
  1. Récupère les top movers pre-market via Alpaca API
  2. Pour chaque candidat, calcule les indicateurs techniques (RSI, Bollinger, moyennes mobiles) via les données OHLCV Alpaca
  3. Scrape/fetch les actualités financières (Yahoo Finance, Finviz, MarketWatch)
  4. Scrape/fetch le sentiment Twitter/X
  5. Claude analyse l'ensemble et attribue un score de confiance par action
  6. Si score >= seuil configurable → signal d'achat
- Chaque décision est loguée avec le détail des signaux dans le trade log

### 3. Executor (Python)
- Reçoit les signaux validés du Scanner
- Pour chaque signal :
  - Vérifie les limites de risque (max 2% / 200$, max 20 positions)
  - Place l'ordre marché via Alpaca API
  - Place les ordres ladder (limit, GTC)
  - Place le stop loss initial (floor)
  - Calcule et enregistre les frais IBKR simulés
  - Écrit tout dans le Gist (position + trade log avec signaux)

### 4. Fee Simulator (Python)
- Modèle IBKR : 0.005$/action, min 1$, max 1% de la valeur du trade
- Appliqué à chaque ordre (achat + vente)
- Frais cumulés dans portfolio.json
- Impact sur le P&L net

### 5. State Manager (Python)
- Abstraction lecture/écriture du Gist privé via `gh` CLI ou GitHub API
- Interface : `read_state()`, `write_state()`, `read_trade_log()`, `append_trade()`
- Préparé pour swap vers DB (abstraction `StateStore`)
- Fichiers dans le Gist :
  - `positions.json` — positions ouvertes, stops, ladder IDs, trailing state
  - `trade_log.json` — historique complet avec signaux et scores
  - `portfolio.json` — capital, P&L, frais cumulés, métriques

### 6. Dashboard (Next.js / Vercel)
- Lit les données depuis le Gist (API GitHub)
- Pages :
  - Positions ouvertes (prix actuel, P&L latent, stop actif)
  - Historique des trades (signaux détaillés, score de confiance, résultat)
  - Performance globale (P&L, win rate, frais cumulés, courbe equity)
- Refresh automatique

## Abstractions prévues pour migration future

| Abstraction | Actuel | Futur |
|-------------|--------|-------|
| `MarketDataProvider` | Poll Alpaca REST (5 min) | WebSocket Alpaca temps réel |
| `StateStore` | Gist privé GitHub | Base de données (Supabase, Turso...) |
| `Scheduler` | GitHub Actions cron | Serveur dédié (Railway, Fly.io) |

## Règles de trading

- Capital initial : 10 000$
- Taille max par position : 2% du capital (200$)
- Positions simultanées max : 20
- Score de confiance : seuil configurable (défaut à définir)
- Sources de signaux : indicateurs techniques (RSI, Bollinger, MM), sentiment Twitter, news financières
- Minimum 3 catégories concordantes avant trade (configurable via seuil)
- Trailing stop : activation à +10%, stop à -5%, remontée tous les +5%
- Kill switch : stop filled → annulation ladder par ID
- Frais simulés : modèle IBKR

## Scheduling GitHub Actions

| Cron | Job | Claude ? | Durée estimée |
|------|-----|----------|---------------|
| 9h20 ET (13h20 UTC) | Scanner pre-market | Oui | ~3-4 min |
| Toutes les 5 min 9h30-16h ET | Monitor | Non | ~30 sec |
| Toutes les heures 9h30-15h30 ET | Scanner complet | Oui | ~3-4 min |

Budget estimé : ~67 min/jour → ~1470 min/mois (free tier : 2000 min)
