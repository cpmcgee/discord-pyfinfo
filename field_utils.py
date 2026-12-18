
from datetime import datetime


def format_dollar_price(price: float):
    if price is None:
        return None
    return "$" + "{:,.2f}".format(round(price, 2))


def format_crypto_price(price: float):
    if price is None:
        return None
    return "{:.10f}".format(price)


def format_two_decimals(number: float):
    if number is None:
        return None
    return "{:.2f}".format(round(number, 2))


def format_quote_price(symbol: str, price: float | None) -> str | None:
    """Format a last/open/high/low quote the same way $price does."""

    if price is None:
        return None
    if _is_crypto_cross(symbol):
        return format_crypto_price(price)
    return format_dollar_price(price)


def _is_crypto_cross(symbol: str) -> bool:
    """True for pairs like ETH-BTC. USD quotes stay on the dollar formatter."""

    lowered = symbol.lower()
    return "-" in lowered and "usd" not in lowered


def get_datetime_from_unix_timestamp(ts):
    if ts is None:
        return None
    return datetime.utcfromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')


def get_date_from_unix_timestamp(ts):
    if ts is None:
        return None
    return datetime.utcfromtimestamp(ts).strftime('%Y-%m-%d')