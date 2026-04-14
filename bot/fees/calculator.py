def calculate_fee(shares: int, price_per_share: float) -> float:
    """
    Calcule les frais de courtage IBKR pour un ordre.

    Modèle : 0.005$/action, min 1$, max 1% de la valeur du trade.

    Args:
        shares: Nombre d'actions (doit être > 0)
        price_per_share: Prix par action (doit être > 0)

    Returns:
        Montant des frais en dollars, arrondi à 2 décimales.

    Raises:
        ValueError: Si shares ou price_per_share <= 0
    """
    if shares <= 0:
        raise ValueError(f"shares must be > 0, got {shares}")
    if price_per_share <= 0:
        raise ValueError(f"price_per_share must be > 0, got {price_per_share}")

    trade_value = shares * price_per_share
    fee_raw = shares * 0.005
    fee = max(1.0, min(fee_raw, trade_value * 0.01))
    return round(fee, 2)


def calculate_round_trip_fees(shares: int, buy_price: float, sell_price: float) -> dict:
    """
    Calcule les frais aller-retour (achat + vente).

    Returns:
        dict avec buy_fee, sell_fee, total_fees
    """
    buy_fee = calculate_fee(shares, buy_price)
    sell_fee = calculate_fee(shares, sell_price)
    return {
        "buy_fee": buy_fee,
        "sell_fee": sell_fee,
        "total_fees": round(buy_fee + sell_fee, 2),
    }
