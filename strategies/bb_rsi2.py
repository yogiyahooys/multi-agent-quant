"""Deterministic Bollinger Bands + RSI(2) two-candle break strategy.

The evaluator is deliberately conservative: a signal is emitted only after a
closed-candle break, RSI pullback, rejection wick, and a further close-confirmation.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from tools.indicators import calculate_bollinger, calculate_rsi


def _number(candle: Dict[str, Any], field: str) -> Optional[float]:
    value = candle.get(field)
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _is_bullish(candle: Dict[str, Any]) -> bool:
    open_price, close = _number(candle, "open"), _number(candle, "close")
    return open_price is not None and close is not None and close > open_price


def _is_bearish(candle: Dict[str, Any]) -> bool:
    open_price, close = _number(candle, "open"), _number(candle, "close")
    return open_price is not None and close is not None and close < open_price


def _has_rejection_wick(candle: Dict[str, Any], side: str) -> bool:
    open_price = _number(candle, "open")
    close = _number(candle, "close")
    high = _number(candle, "high")
    low = _number(candle, "low")
    if None in (open_price, close, high, low):
        return False
    body = abs(close - open_price)
    if body == 0:
        return False
    if side == "short":
        upper_wick = high - max(open_price, close)
        return close < open_price and upper_wick >= body * 0.5
    lower_wick = min(open_price, close) - low
    return close > open_price and lower_wick >= body * 0.5


def evaluate_bb_rsi2_setup(
    rates: List[Dict[str, Any]],
    rsi_period: int = 2,
    bollinger_period: int = 20,
    bollinger_stddev: float = 2.0,
    overbought: float = 65.0,
    oversold: float = 35.0,
) -> Dict[str, Any]:
    """Return a confirmed BUY/SELL setup or HOLD with a transparent reason."""
    hold = {
        "strategy": "bb_rsi2_two_candle_break",
        "status": "NO_SETUP",
        "action": "HOLD",
        "reason": "The complete break-pullback-rejection-confirmation sequence is absent.",
    }
    if rsi_period <= 0 or bollinger_period <= 1:
        return {**hold, "reason": "Indicator periods must be positive."}
    if len(rates) < bollinger_period + 4:
        return {**hold, "reason": "Not enough closed candles for Bollinger and setup validation."}

    candles: List[Dict[str, float]] = []
    for rate in rates:
        values = {key: _number(rate, key) for key in ("open", "high", "low", "close")}
        if any(value is None for value in values.values()):
            return {**hold, "reason": "Candle data is incomplete or non-numeric."}
        candles.append(values)  # type: ignore[arg-type]

    closes = [candle["close"] for candle in candles]
    break_index = len(candles) - 4
    first, second = candles[break_index - 2], candles[break_index - 1]
    break_candle = candles[break_index]
    pullback = candles[break_index + 1]
    rejection = candles[break_index + 2]
    confirmation = candles[break_index + 3]

    bands = calculate_bollinger(
        closes[:break_index], bollinger_period, bollinger_stddev
    )
    if bands is None:
        return {**hold, "reason": "Not enough history to calculate Bollinger context."}

    rsi2 = calculate_rsi(closes[: break_index + 2], rsi_period)
    if rsi2 is None:
        return {**hold, "reason": "Not enough history to calculate RSI(2) at pullback."}

    # SHORT: two bullish candles near the upper band, bearish break, RSI pullback,
    # bearish upper-wick rejection, then a close below that rejection candle.
    short_break = (
        _is_bullish(first)
        and _is_bullish(second)
        and _is_bearish(break_candle)
        and break_candle["close"] < min(first["low"], second["low"])
        and max(first["high"], second["high"]) >= bands["upper"]
    )
    short_confirmed = (
        short_break
        and _is_bullish(pullback)
        and rsi2 >= overbought
        and _has_rejection_wick(rejection, "short")
        and _is_bearish(confirmation)
        and confirmation["close"] < rejection["low"]
    )
    if short_confirmed:
        return {
            "strategy": "bb_rsi2_two_candle_break",
            "status": "CONFIRMED",
            "action": "SELL",
            "rsi2_at_pullback": round(rsi2, 2),
            "bollinger_upper_at_break": bands["upper"],
            "entry_reference": confirmation["close"],
            "invalidation_level": max(pullback["high"], rejection["high"]),
            "reason": "Upper-band context, bearish break of two bullish candles, RSI(2) pullback to overbought, bearish rejection wick, and close-confirmation below the rejection low.",
        }

    # LONG: exact inverse at the lower band.
    long_break = (
        _is_bearish(first)
        and _is_bearish(second)
        and _is_bullish(break_candle)
        and break_candle["close"] > max(first["high"], second["high"])
        and min(first["low"], second["low"]) <= bands["lower"]
    )
    long_confirmed = (
        long_break
        and _is_bearish(pullback)
        and rsi2 <= oversold
        and _has_rejection_wick(rejection, "long")
        and _is_bullish(confirmation)
        and confirmation["close"] > rejection["high"]
    )
    if long_confirmed:
        return {
            "strategy": "bb_rsi2_two_candle_break",
            "status": "CONFIRMED",
            "action": "BUY",
            "rsi2_at_pullback": round(rsi2, 2),
            "bollinger_lower_at_break": bands["lower"],
            "entry_reference": confirmation["close"],
            "invalidation_level": min(pullback["low"], rejection["low"]),
            "reason": "Lower-band context, bullish break of two bearish candles, RSI(2) pullback to oversold, bullish rejection wick, and close-confirmation above the rejection high.",
        }

    return {**hold, "rsi2_at_pullback": round(rsi2, 2), "bollinger": bands}





def evaluate_bb_rsi2_exit(
    rates: List[Dict[str, Any]],
    side: str,
    rsi_period: int = 2,
    short_take_profit_level: float = 35.0,
    long_take_profit_level: float = 65.0,
) -> Dict[str, Any]:
    """Return an advisory TP1 condition; this function never closes a position."""
    closes = [_number(rate, "close") for rate in rates]
    if any(value is None for value in closes):
        return {"should_take_profit": False, "status": "UNAVAILABLE", "reason": "Candle data is incomplete."}
    rsi2 = calculate_rsi(closes, rsi_period)  # type: ignore[arg-type]
    if rsi2 is None:
        return {"should_take_profit": False, "status": "UNAVAILABLE", "reason": "Not enough history for RSI(2)."}

    normalized_side = side.strip().lower()
    if normalized_side in ("sell", "short"):
        hit = rsi2 <= short_take_profit_level
        target = short_take_profit_level
    elif normalized_side in ("buy", "long"):
        hit = rsi2 >= long_take_profit_level
        target = long_take_profit_level
    else:
        return {"should_take_profit": False, "status": "UNAVAILABLE", "reason": "Position side must be BUY/SELL or long/short."}

    return {
        "should_take_profit": hit,
        "status": "TP1_REACHED" if hit else "HOLD_POSITION",
        "rsi2": round(rsi2, 2),
        "target_level": target,
        "reason": (
            "RSI(2) reached the configured TP1 level."
            if hit
            else "RSI(2) has not reached the configured TP1 level."
        ),
    }
