from models.message import Message
import json
import traceback
import urllib.error
import urllib.request
import field_utils
import discord
from data_sources import data_fetcher
from models.price_info import PriceInfo
from models.valuation_metrics import ValuationMetrics


# Shared config object which contains ui-modifyable runtime settings
# Will be populated on startup by listener
config = None

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)

def get_price_info_msg(symbol: str):
    """Get price info for a given symbol."""

    try:
        info: PriceInfo = data_fetcher.get_price_infos([symbol])[0]

        last, open, high, low = format_price_info(
            symbol, 
            info.day_last_price, 
            info.day_open_price, 
            info.day_high_price, 
            info.day_low_price
        )

        res = f"""\
        \n{info.asset_name}
        Last:  **{last}**
        Open: {open}
        High:  {high}
        Low:   {low}
        """

        return res
    except Exception as e:
        traceback.print_exc()
        return f"I ran into a problem getting price info for {symbol.upper()}"


def format_price_info(symbol: str, last: float, open: float, high: float, low: float):
    """Format price values for display."""

    is_crypto = ('-' in symbol.lower() and 'usd' not in symbol.lower())

    if is_crypto:
        last = field_utils.format_crypto_price(last)
        open = field_utils.format_crypto_price(open)
        high = field_utils.format_crypto_price(high)
        low = field_utils.format_crypto_price(low)
        
        return last, open, high, low
    else:
        last = field_utils.format_dollar_price(last)
        open = field_utils.format_dollar_price(open)
        high = field_utils.format_dollar_price(high)
        low = field_utils.format_dollar_price(low)
        
        return last, open, high, low


def _chat_completions_url(api_url: str) -> str:
    """Generate the full URL for chat completions endpoint."""

    url = api_url.rstrip("/")
    if url.endswith("/chat/completions"):
        return url
    return f"{url}/chat/completions"


def get_chat_response_msg(query: str, history: list[Message])-> str:
    """Generate a chat response based on the query."""

    try:
        payload = {
            "model": config["model"],
            "messages": _format_message_payload(history),
            "max_completion_tokens": 750,
            "max_tokens": 750
        }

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

        return body["choices"][0]["message"]["content"]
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


def get_valuation_metrics_msg(symbol):
    """Get valuation metrics for a given symbol."""

    try:
        info: ValuationMetrics = data_fetcher.get_valuation_metrics([symbol])[0]

        res = f"""\
        \n{info.asset_name}
        Market Cap: {field_utils.format_dollar_price(info.market_cap)}
        Price/Book: {field_utils.format_two_decimals(info.price_to_book)}
        P/E Ratio (TTM):  {field_utils.format_two_decimals(info.ttm_pe_ratio)}
        PEG Ratio (TTM): {field_utils.format_two_decimals(info.ttm_peg_ratio)}
        """

        return res
    except:
        traceback.print_exc()
        return f"I ran into a problem getting price info for {symbol.upper()}"

def _format_message_payload(history: list[Message])-> list[dict]:
    formatted_history = [{"role": "user" if msg.is_user else "assistant", "content": msg.content} for msg in history]
    return[
        *formatted_history,
        {"role": "developer", "content": ""},
    ]

def _get_system_prompt():
    return """You are a helpful assistant. Respond only to the most recent user message. 
Do not re-answer, restate, or summarize previous turns unless the user explicitly asks you to. 
Be concise and stay focused on the current request."""