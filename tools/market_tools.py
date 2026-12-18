"""OpenAI tools for the price and valuation lookups."""

from typing import Any, Callable
import json

import field_utils
from data_sources import data_fetcher


ToolHandler = Callable[[dict[str, Any]], dict[str, Any]]

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_price",
            "description": (
                "Get the latest price, open, day high, and day low for one stock, ETF, "
                "or crypto ticker. Use this when the user asks what a ticker is trading at."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol": {
                        "type": "string",
                        "description": "Ticker symbol. Examples: MSFT, SPY, BTC-USD, ETH-BTC.",
                    }
                },
                "required": ["symbol"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_valuation",
            "description": (
                "Get valuation metrics for one stock ticker: market cap, price-to-book, "
                "trailing P/E, and trailing PEG. Use this when the user asks about "
                "valuation or multiples."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "symbol": {
                        "type": "string",
                        "description": "Stock ticker symbol. Example: MSFT.",
                    }
                },
                "required": ["symbol"],
            },
        },
    },
]


def run_tool(name: str, arguments: dict[str, Any]) -> str:
    """Run one tool and return a JSON string for a tool message."""

    return json.dumps(_HANDLERS[name](arguments))


def _get_price(arguments: dict[str, Any]) -> dict[str, Any]:
    symbol = arguments["symbol"].strip().upper()
    infos = data_fetcher.get_price_infos([symbol])
    if not infos:
        return {"error": f"No price data for {symbol}"}

    info = infos[0]
    return {
        "symbol": info.symbol,
        "asset_name": info.asset_name,
        "last": info.day_last_price,
        "open": info.day_open_price,
        "high": info.day_high_price,
        "low": info.day_low_price,
        "last_display": field_utils.format_quote_price(info.symbol, info.day_last_price),
        "open_display": field_utils.format_quote_price(info.symbol, info.day_open_price),
        "high_display": field_utils.format_quote_price(info.symbol, info.day_high_price),
        "low_display": field_utils.format_quote_price(info.symbol, info.day_low_price),
    }


def _get_valuation(arguments: dict[str, Any]) -> dict[str, Any]:
    symbol = arguments["symbol"].strip().upper()
    metrics = data_fetcher.get_valuation_metrics([symbol])
    if not metrics:
        return {"error": f"No valuation data for {symbol}"}

    info = metrics[0]
    return {
        "symbol": info.symbol,
        "asset_name": info.asset_name,
        "market_cap": info.market_cap,
        "price_to_book": info.price_to_book,
        "ttm_pe_ratio": info.ttm_pe_ratio,
        "ttm_peg_ratio": info.ttm_peg_ratio,
        "market_cap_display": field_utils.format_dollar_price(info.market_cap),
        "price_to_book_display": field_utils.format_two_decimals(info.price_to_book),
        "ttm_pe_display": field_utils.format_two_decimals(info.ttm_pe_ratio),
        "ttm_peg_display": field_utils.format_two_decimals(info.ttm_peg_ratio),
    }


_HANDLERS: dict[str, ToolHandler] = {
    "get_price": _get_price,
    "get_valuation": _get_valuation,
}
