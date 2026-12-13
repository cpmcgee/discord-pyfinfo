from typing import List, Optional
import traceback
import json

import yfinance as yf

import field_utils
from models.price_info import PriceInfo
from models.valuation_metrics import ValuationMetrics


def get_valuation_metrics(symbols: List[str]) -> Optional[List[ValuationMetrics]]:
    tickers = _load_tickers(symbols)
    if tickers is None:
        return None

    metrics = []
    for symbol, ticker in tickers.items():
        try:
            info = _info(ticker)
            metrics.append(ValuationMetrics(
                asset_name=_asset_name(info, symbol),
                symbol=_symbol(info, symbol),
                ttm_pe_ratio=_as_float(info.get('trailingPE')),
                market_cap=_as_float(info.get('marketCap')),
                price_to_book=_as_float(info.get('priceToBook')),
                ttm_peg_ratio=_as_float(info.get('trailingPegRatio')),
            ))
        except Exception:
            print("Error getting FinancialMetrics for: " + symbol)
            traceback.print_exc()
    return metrics or None


def get_price_infos(symbols: List[str]) -> Optional[List[PriceInfo]]:
    tickers = _load_tickers(symbols)
    if tickers is None:
        return None

    prices = []
    for symbol, ticker in tickers.items():
        try:
            info = _info(ticker)
            fast = ticker.fast_info
            prices.append(PriceInfo(
                asset_name=_asset_name(info, symbol),
                symbol=_symbol(info, symbol),
                day_last_price=_fast_float(fast, 'lastPrice', 'last_price'),
                day_open_price=_fast_float(fast, 'open'),
                day_low_price=_fast_float(fast, 'dayLow', 'day_low'),
                day_high_price=_fast_float(fast, 'dayHigh', 'day_high'),
            ))
        except Exception:
            print("Error getting PriceInfos for: " + symbol)
            traceback.print_exc()
    return prices or None


def _load_tickers(symbols: List[str]):
    try:
        loaded = yf.Tickers(" ".join(symbols))
        return loaded.tickers
    except Exception:
        print("Error loading tickers for: " + str(symbols))
        traceback.print_exc()
        return None


def _info(ticker) -> dict:
    info = ticker.info
    return info if isinstance(info, dict) else {}


def _asset_name(info: dict, symbol: str) -> str:
    return info.get('shortName') or info.get('longName') or info.get('displayName') or symbol


def _symbol(info: dict, symbol: str) -> str:
    return info.get('symbol') or symbol


def _fast_float(fast_info, *keys) -> Optional[float]:
    for key in keys:
        try:
            value = fast_info.get(key)
        except Exception:
            value = None
        parsed = _as_float(value)
        if parsed is not None:
            return parsed
    return None


def _as_float(value) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
