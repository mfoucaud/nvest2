import pytest
from bot.fees import calculate_fee, calculate_round_trip_fees


class TestCalculateFee:
    """Test suite for calculate_fee function."""

    def test_min_fee_applied(self):
        """Test case where min fee (1.00$) is applied."""
        # 100 actions à 50$ → trade_value=5000$, fee_raw=0.50$ → applique min
        fee = calculate_fee(100, 50.0)
        assert fee == 1.00

    def test_normal_case(self):
        """Test case where fee is within normal bounds."""
        # 500 actions à 50$ → trade_value=25000$, fee_raw=2.50$ → dans les bornes
        fee = calculate_fee(500, 50.0)
        assert fee == 2.50

    def test_max_fee_applied(self):
        """Test case where max fee (1% of trade value) is applied."""
        # 100000 actions à 0.10$ → trade_value=10000$, fee_raw=500$ → applique max (1% = 100$)
        fee = calculate_fee(100000, 0.10)
        assert fee == 100.00

    def test_rounding_to_two_decimals(self):
        """Test that fee is correctly rounded to 2 decimal places."""
        # 333 actions à 33.33$ → fee_raw = 1.665$ → should round to 1.67
        fee = calculate_fee(333, 33.33)
        assert fee == round(333 * 0.005, 2)
        assert isinstance(fee, float)
        # Check that it has at most 2 decimal places
        assert fee == round(fee, 2)

    def test_invalid_shares_zero(self):
        """Test that ValueError is raised when shares is 0."""
        with pytest.raises(ValueError, match="shares must be > 0"):
            calculate_fee(0, 50.0)

    def test_invalid_shares_negative(self):
        """Test that ValueError is raised when shares is negative."""
        with pytest.raises(ValueError, match="shares must be > 0"):
            calculate_fee(-100, 50.0)

    def test_invalid_price_zero(self):
        """Test that ValueError is raised when price_per_share is 0."""
        with pytest.raises(ValueError, match="price_per_share must be > 0"):
            calculate_fee(100, 0.0)

    def test_invalid_price_negative(self):
        """Test that ValueError is raised when price_per_share is negative."""
        with pytest.raises(ValueError, match="price_per_share must be > 0"):
            calculate_fee(100, -50.0)

    def test_edge_case_large_price_small_shares(self):
        """Test edge case with large price and small shares."""
        # 1 action à 1000$ → trade_value=1000$, fee_raw=0.005$ → applique min
        fee = calculate_fee(1, 1000.0)
        assert fee == 1.00

    def test_edge_case_small_price_large_shares(self):
        """Test edge case with small price and large shares."""
        # 10000 actions à 0.01$ → trade_value=100$, fee_raw=50$ → max = 1$
        fee = calculate_fee(10000, 0.01)
        assert fee == 1.00


class TestCalculateRoundTripFees:
    """Test suite for calculate_round_trip_fees function."""

    def test_round_trip_basic(self):
        """Test basic round trip fee calculation."""
        result = calculate_round_trip_fees(100, 50.0, 52.0)
        assert "buy_fee" in result
        assert "sell_fee" in result
        assert "total_fees" in result
        assert result["buy_fee"] == 1.00
        assert result["sell_fee"] == 1.00
        assert result["total_fees"] == 2.00

    def test_round_trip_asymmetric_prices(self):
        """Test round trip with different buy and sell prices."""
        # 500 actions: buy @ 50 → fee_raw=2.50, sell @ 60 → fee_raw=2.50 (same fee per share)
        result = calculate_round_trip_fees(500, 50.0, 60.0)
        assert result["buy_fee"] == 2.50
        assert result["sell_fee"] == 2.50
        assert result["total_fees"] == 5.00

    def test_round_trip_fees_sum(self):
        """Test that total_fees equals buy_fee + sell_fee."""
        result = calculate_round_trip_fees(250, 40.0, 45.0)
        assert result["total_fees"] == round(result["buy_fee"] + result["sell_fee"], 2)

    def test_round_trip_with_max_fee(self):
        """Test round trip when max fee is applied."""
        result = calculate_round_trip_fees(100000, 0.10, 0.11)
        assert result["buy_fee"] == 100.00  # max applied
        assert result["sell_fee"] == 110.00  # max applied (1% of 11000)
        assert result["total_fees"] == 210.00
