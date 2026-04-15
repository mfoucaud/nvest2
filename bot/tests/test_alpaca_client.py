import pytest
from unittest.mock import patch, MagicMock
from bot.executor.alpaca_client import AlpacaClient
from bot.executor.models import OrderRef


def make_client():
    return AlpacaClient(
        api_key="test_key",
        api_secret="test_secret",
        base_url="https://paper-api.alpaca.markets/v2",
    )


def mock_response(json_data, status_code=200):
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data
    resp.raise_for_status = MagicMock()
    return resp


class TestAlpacaClient:
    def setup_method(self):
        self.client = make_client()

    def test_get_latest_price_uses_ask(self):
        data = {"quote": {"ap": 150.25, "bp": 150.10}}
        with patch.object(self.client._session, "get", return_value=mock_response(data)):
            price = self.client.get_latest_price("AAPL")
        assert price == pytest.approx(150.25)

    def test_get_latest_price_fallback_to_bid(self):
        data = {"quote": {"ap": 0, "bp": 149.99}}
        with patch.object(self.client._session, "get", return_value=mock_response(data)):
            price = self.client.get_latest_price("AAPL")
        assert price == pytest.approx(149.99)

    def test_get_latest_price_raises_on_no_data(self):
        data = {"quote": {"ap": 0, "bp": 0}}
        with patch.object(self.client._session, "get", return_value=mock_response(data)):
            with pytest.raises(ValueError, match="No price data"):
                self.client.get_latest_price("AAPL")

    def test_market_buy_returns_order_ref(self):
        data = {"id": "order-123"}
        with patch.object(self.client._session, "post", return_value=mock_response(data)):
            ref = self.client.market_buy("AAPL", 5)
        assert isinstance(ref, OrderRef)
        assert ref.order_id == "order-123"
        assert ref.side == "buy"
        assert ref.order_type == "market"
        assert ref.qty == 5
        assert ref.price == 0.0

    def test_place_limit_sell_returns_order_ref(self):
        data = {"id": "order-456"}
        with patch.object(self.client._session, "post", return_value=mock_response(data)):
            ref = self.client.place_limit_sell("AAPL", 2, 157.50)
        assert ref.order_id == "order-456"
        assert ref.side == "sell"
        assert ref.order_type == "limit"
        assert ref.price == 157.50

    def test_place_stop_sell_returns_order_ref(self):
        data = {"id": "order-789"}
        with patch.object(self.client._session, "post", return_value=mock_response(data)):
            ref = self.client.place_stop_sell("AAPL", 6, 142.50)
        assert ref.order_id == "order-789"
        assert ref.order_type == "stop"
        assert ref.price == 142.50

    def test_cancel_order_calls_delete(self):
        with patch.object(self.client._session, "delete", return_value=mock_response({})) as mock_del:
            self.client.cancel_order("order-123")
        mock_del.assert_called_once()
        assert "order-123" in mock_del.call_args[0][0]
