from typing import Any
import json
import traceback
import urllib.error
import urllib.request

import field_utils
from data_sources import data_fetcher
from models.message import Message
from models.price_info import PriceInfo
from models.valuation_metrics import ValuationMetrics
from tools.market_tools import TOOL_DEFINITIONS, run_tool


# Shared config object which contains ui-modifyable runtime settings.
# Populated on startup by listener.
config = None

_BASE_SYSTEM_PROMPT = """You are a helpful assistant in a Discord server about finance and economics.

You have tools for live market data:
- get_price: latest trade, open, day high, and day low for a stock, ETF, or crypto ticker
- get_valuation: market cap, price-to-book, trailing P/E, and trailing PEG for a stock

Call a tool whenever the user asks for a price, quote, or valuation of a specific ticker. Quote the display fields from the tool result. If the tool returns an error, say that you could not look it up. Never invent market data.
You MUST call a tool when asked for ticker price, valuation metrics or quotes. The tools are the only way you can get up to date information.

Answer only the latest user message. Be concise."""


def get_price_info_msg(symbol: str) -> str:
    """Get price info for a given symbol."""

    symbol = symbol.strip().upper()
    try:
        infos = data_fetcher.get_price_infos([symbol])
        if not infos:
            return f"I ran into a problem getting price info for {symbol}"

        info: PriceInfo = infos[0]
        last, open_price, high, low = format_price_info(
            info.symbol,
            info.day_last_price,
            info.day_open_price,
            info.day_high_price,
            info.day_low_price,
        )

        return f"""\
        \n{info.asset_name}
        Last:  **{last}**
        Open: {open_price}
        High:  {high}
        Low:   {low}
        """
    except Exception:
        traceback.print_exc()
        return f"I ran into a problem getting price info for {symbol}"


def format_price_info(
    symbol: str,
    last: float | None,
    open_price: float | None,
    high: float | None,
    low: float | None,
) -> tuple[str | None, str | None, str | None, str | None]:
    """Format price values for display."""

    return (
        field_utils.format_quote_price(symbol, last),
        field_utils.format_quote_price(symbol, open_price),
        field_utils.format_quote_price(symbol, high),
        field_utils.format_quote_price(symbol, low),
    )


def get_valuation_metrics_msg(symbol: str) -> str:
    """Get valuation metrics for a given symbol."""

    symbol = symbol.strip().upper()
    try:
        metrics = data_fetcher.get_valuation_metrics([symbol])
        if not metrics:
            return f"I ran into a problem getting valuation info for {symbol}"

        info: ValuationMetrics = metrics[0]
        return f"""\
        \n{info.asset_name}
        Market Cap: {field_utils.format_dollar_price(info.market_cap)}
        Price/Book: {field_utils.format_two_decimals(info.price_to_book)}
        P/E Ratio (TTM):  {field_utils.format_two_decimals(info.ttm_pe_ratio)}
        PEG Ratio (TTM): {field_utils.format_two_decimals(info.ttm_peg_ratio)}
        """
    except Exception:
        traceback.print_exc()
        return f"I ran into a problem getting valuation info for {symbol}"


def get_chat_response_msg(history: list[Message]) -> str:
    """Generate a chat response, running market tools when the model asks for them."""

    messages = _format_message_payload(history)
    try:
        # One tool round, then a follow-up completion with the results. Both tools
        # can be requested together in that single round.
        message = _post_chat(messages, include_tools=True)
        tool_calls = message.get("tool_calls")
        if not tool_calls:
            return message["content"]

        messages.append(message)
        for call in tool_calls:
            name = call["function"]["name"]
            arguments = json.loads(call["function"]["arguments"])
            result = run_tool(name, arguments)
            print(f"Tool call: {name} {call['function']['arguments']} -> {result}")
            messages.append({
                "role": "tool",
                "tool_call_id": call["id"],
                "content": result,
            })

        message = _post_chat(messages, include_tools=False)
        return message["content"]
    except urllib.error.HTTPError as e:
        traceback.print_exc()
        error_body = e.read().decode("utf-8", errors="replace")
        print(f"HTTP {e.code} {e.reason}")
        print(e.headers)
        print(error_body)
        return "I ran into a problem processing your request."
    except (urllib.error.URLError, KeyError, json.JSONDecodeError, TypeError, ValueError):
        traceback.print_exc()
        return "I ran into a problem processing your request."


def _chat_completions_url(api_url: str) -> str:
    """Generate the full URL for chat completions endpoint."""

    url = api_url.rstrip("/")
    if url.endswith("/chat/completions"):
        return url
    return f"{url}/chat/completions"


def _post_chat(messages: list[dict[str, Any]], include_tools: bool) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": config["model"],
        "messages": messages,
        "max_tokens": 750,
    }
    if include_tools:
        payload["tools"] = TOOL_DEFINITIONS
        payload["tool_choice"] = "auto"

    headers = {"Content-Type": "application/json"}
    api_key = config.get("openai_api_key")
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    url = _chat_completions_url(config["api_url"])
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        body = json.loads(response.read().decode("utf-8"))
    return body["choices"][0]["message"]


def _format_message_payload(history: list[Message]) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = [{"role": "system", "content": _system_prompt()}]
    for msg in history:
        content = msg.content.strip()
        if not content:
            continue
        messages.append({
            "role": "user" if msg.is_user else "assistant",
            "content": content,
        })
    return messages


def _system_prompt() -> str:
    custom = str(config.get("custom_prompt", "")).strip()
    if not custom:
        return _BASE_SYSTEM_PROMPT
    return f"{_BASE_SYSTEM_PROMPT}\n\nAdditional instructions:\n{custom}"
