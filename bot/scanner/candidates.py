import requests
from bs4 import BeautifulSoup


_DEFAULT_WATCHLIST = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "NFLX",
    "AMD", "INTC", "CRM", "ORCL", "ADBE", "PYPL", "SQ", "SHOP",
    "JPM", "BAC", "GS", "MS", "V", "MA", "AMGN", "MRNA",
    "XOM", "CVX", "BA", "CAT", "F", "GM",
]

_MAX_CANDIDATES = 40


def _fetch_finviz_gainers() -> list:
    try:
        url = "https://finviz.com/screener.ashx?v=111&s=ta_topgainers&f=sh_avgvol_o500"
        resp = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        tickers = []
        for row in soup.select("tr.styled-row"):
            cells = row.find_all("td")
            if len(cells) > 1:
                ticker = cells[1].get_text(strip=True)
                if ticker and ticker.isalpha() and len(ticker) <= 5:
                    tickers.append(ticker)
        return tickers[:20]
    except Exception:
        return []


def get_candidates(extra_symbols: list = None) -> list:
    candidates = list(_DEFAULT_WATCHLIST)
    candidates.extend(_fetch_finviz_gainers())
    if extra_symbols:
        candidates.extend(extra_symbols)

    seen = set()
    result = []
    for s in candidates:
        if s not in seen:
            seen.add(s)
            result.append(s)
        if len(result) >= _MAX_CANDIDATES:
            break
    return result
