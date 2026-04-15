import requests
from .models import OrderRef

_DATA_URL = "https://data.alpaca.markets/v2"


class AlpacaClient:
    def __init__(self, api_key: str, api_secret: str, base_url: str):
        self._base_url = base_url.rstrip("/")
        self._session = requests.Session()
        self._session.headers.update({
            "APCA-API-KEY-ID": api_key,
            "APCA-API-SECRET-KEY": api_secret,
        })

    def get_latest_price(self, symbol: str) -> float:
        url = f"{_DATA_URL}/stocks/{symbol}/quotes/latest"
        resp = self._session.get(url, params={"feed": "iex"}, timeout=10)
        resp.raise_for_status()
        quote = resp.json().get("quote", {})
        price = quote.get("ap") or quote.get("bp")
        if not price:
            raise ValueError(f"No price data for {symbol}")
        return float(price)

    def market_buy(self, symbol: str, qty: int) -> OrderRef:
        payload = {
            "symbol": symbol,
            "qty": str(qty),
            "side": "buy",
            "type": "market",
            "time_in_force": "day",
        }
        resp = self._session.post(f"{self._base_url}/orders", json=payload, timeout=10)
        resp.raise_for_status()
        return OrderRef(
            order_id=resp.json()["id"],
            symbol=symbol,
            side="buy",
            order_type="market",
            qty=qty,
            price=0.0,
        )

    def place_limit_sell(self, symbol: str, qty: int, limit_price: float) -> OrderRef:
        payload = {
            "symbol": symbol,
            "qty": str(qty),
            "side": "sell",
            "type": "limit",
            "time_in_force": "gtc",
            "limit_price": str(round(limit_price, 2)),
        }
        resp = self._session.post(f"{self._base_url}/orders", json=payload, timeout=10)
        resp.raise_for_status()
        return OrderRef(
            order_id=resp.json()["id"],
            symbol=symbol,
            side="sell",
            order_type="limit",
            qty=qty,
            price=limit_price,
        )

    def place_stop_sell(self, symbol: str, qty: int, stop_price: float) -> OrderRef:
        payload = {
            "symbol": symbol,
            "qty": str(qty),
            "side": "sell",
            "type": "stop",
            "time_in_force": "gtc",
            "stop_price": str(round(stop_price, 2)),
        }
        resp = self._session.post(f"{self._base_url}/orders", json=payload, timeout=10)
        resp.raise_for_status()
        return OrderRef(
            order_id=resp.json()["id"],
            symbol=symbol,
            side="sell",
            order_type="stop",
            qty=qty,
            price=stop_price,
        )

    def cancel_order(self, order_id: str) -> None:
        resp = self._session.delete(f"{self._base_url}/orders/{order_id}", timeout=10)
        resp.raise_for_status()
