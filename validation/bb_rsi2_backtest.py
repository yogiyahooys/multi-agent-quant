"""Bar-by-bar historical validation for the deterministic BB + RSI(2) setup.

Signals are evaluated only on closed bars and filled at the next bar's open.
If stop-loss and an RSI TP condition occur on the same bar, the stop wins.
Results are reported in R multiples; monetary results require broker-specific
contract and tick-value modelling and are intentionally not guessed here.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from strategies.bb_rsi2 import evaluate_bb_rsi2_exit, evaluate_bb_rsi2_setup


def _valid_rates(rates: List[Dict[str, Any]]) -> List[Dict[str, float]]:
    cleaned: List[Dict[str, float]] = []
    for index, row in enumerate(rates):
        try:
            candle = {
                key: float(row[key])
                for key in ("open", "high", "low", "close")
            }
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Invalid OHLC data at row {index}: {exc}") from exc
        if candle["high"] < max(candle["open"], candle["close"], candle["low"]):
            raise ValueError(f"Invalid high at row {index}")
        if candle["low"] > min(candle["open"], candle["close"], candle["high"]):
            raise ValueError(f"Invalid low at row {index}")
        cleaned.append(candle)
    return cleaned


def _metrics(trades: List[Dict[str, Any]]) -> Dict[str, Any]:
    rs = [float(trade["r_multiple"]) for trade in trades]
    wins = [value for value in rs if value > 0]
    losses = [value for value in rs if value < 0]
    gross_profit = sum(wins)
    gross_loss = abs(sum(losses))
    equity = peak = 0.0
    max_drawdown = 0.0
    for value in rs:
        equity += value
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, peak - equity)
    count = len(rs)
    return {
        "trade_count": count,
        "win_rate": len(wins) / count if count else 0.0,
        "profit_factor": gross_profit / gross_loss if gross_loss else (None if gross_profit else 0.0),
        "net_r": sum(rs),
        "average_r": sum(rs) / count if count else 0.0,
        "expectancy_r": sum(rs) / count if count else 0.0,
        "max_drawdown_r": max_drawdown,
        "gross_profit_r": gross_profit,
        "gross_loss_r": gross_loss,
    }


def run_bb_rsi2_backtest(
    rates: List[Dict[str, Any]],
    *,
    rsi_period: int = 2,
    bollinger_period: int = 20,
    bollinger_stddev: float = 2.0,
    overbought: float = 65.0,
    oversold: float = 35.0,
    risk_per_trade: float = 0.01,
    max_holding_bars: int = 96,
    spread_price: float = 0.0,
    slippage_price: float = 0.0,
) -> Dict[str, Any]:
    """Backtest one symbol/timeframe; output is R-based, not broker currency."""
    candles = _valid_rates(rates)
    if not 0 < risk_per_trade <= 0.02:
        raise ValueError("risk_per_trade must be > 0 and <= 0.02 (2% hard cap)")
    if max_holding_bars < 1:
        raise ValueError("max_holding_bars must be at least 1")
    if spread_price < 0 or slippage_price < 0:
        raise ValueError("spread_price and slippage_price cannot be negative")

    trades: List[Dict[str, Any]] = []
    position: Optional[Dict[str, Any]] = None
    warmup = bollinger_period + 4

    for index in range(warmup, len(candles)):
        candle = candles[index]
        if position is not None:
            side = position["side"]
            stop = float(position["stop"])
            stop_hit = candle["high"] >= stop if side == "SELL" else candle["low"] <= stop
            if stop_hit:
                # Conservative gap handling: if the bar opens beyond the stop, use its open.
                raw_exit = max(stop, candle["open"]) if side == "SELL" else min(stop, candle["open"])
                exit_price = raw_exit + slippage_price if side == "SELL" else raw_exit - slippage_price
                _finish_trade(trades, position, exit_price, index, "stop_loss", rates[index].get("time"))
                position = None
                continue

            exit_hint = evaluate_bb_rsi2_exit(
                candles[: index + 1],
                side=side.lower(),
                rsi_period=rsi_period,
                short_take_profit_level=oversold,
                long_take_profit_level=overbought,
            )
            held = index - int(position["entry_index"])
            if exit_hint.get("should_take_profit"):
                raw_exit = candle["close"]
                exit_price = raw_exit + spread_price / 2 + slippage_price if side == "SELL" else raw_exit - spread_price / 2 - slippage_price
                _finish_trade(trades, position, exit_price, index, "rsi2_tp1", rates[index].get("time"))
                position = None
                continue
            if held >= max_holding_bars:
                raw_exit = candle["close"]
                exit_price = raw_exit + spread_price / 2 + slippage_price if side == "SELL" else raw_exit - spread_price / 2 - slippage_price
                _finish_trade(trades, position, exit_price, index, "max_holding_bars", rates[index].get("time"))
                position = None
                continue

        if position is not None:
            continue

        setup = evaluate_bb_rsi2_setup(
            candles[: index + 1],
            rsi_period=rsi_period,
            bollinger_period=bollinger_period,
            bollinger_stddev=bollinger_stddev,
            overbought=overbought,
            oversold=oversold,
        )
        if setup.get("status") != "CONFIRMED" or setup.get("action") not in ("BUY", "SELL"):
            continue
        if index + 1 >= len(candles):
            continue

        side = str(setup["action"])
        stop = float(setup.get("invalidation_level", 0.0))
        next_open = float(candles[index + 1]["open"])
        entry = next_open + spread_price / 2 + slippage_price if side == "BUY" else next_open - spread_price / 2 - slippage_price
        risk_distance = entry - stop if side == "BUY" else stop - entry
        if risk_distance <= 0:
            continue
        position = {
            "side": side,
            "entry": entry,
            "stop": stop,
            "risk_distance": risk_distance,
            "entry_index": index + 1,
            "entry_time": rates[index + 1].get("time"),
            "signal_index": index,
        }

    if position is not None:
        last_index = len(candles) - 1
        last_close = candles[last_index]["close"]
        side = position["side"]
        exit_price = last_close + spread_price / 2 + slippage_price if side == "SELL" else last_close - spread_price / 2 - slippage_price
        _finish_trade(trades, position, exit_price, last_index, "end_of_data", rates[last_index].get("time"))

    return {
        "strategy": "bb_rsi2_two_candle_break",
        "assumptions": {
            "signal_on_closed_candle": True,
            "entry": "next_candle_open",
            "stop_first_if_stop_and_exit_overlap": True,
            "spread_price": spread_price,
            "slippage_price_per_side": slippage_price,
            "risk_per_trade": risk_per_trade,
            "risk_per_trade_is_metadata_only": True,
            "pnl_unit": "R_multiple",
            "commission_and_swap_included": False,
        },
        "metrics": _metrics(trades),
        "trades": trades,
    }


def _finish_trade(
    trades: List[Dict[str, Any]],
    position: Dict[str, Any],
    exit_price: float,
    exit_index: int,
    reason: str,
    exit_time: Any = None,
) -> None:
    side = position["side"]
    entry = float(position["entry"])
    distance = float(position["risk_distance"])
    pnl = exit_price - entry if side == "BUY" else entry - exit_price
    trades.append({
        "side": side,
        "entry_price": entry,
        "stop_price": position["stop"],
        "exit_price": exit_price,
        "risk_distance": distance,
        "r_multiple": pnl / distance,
        "signal_index": position["signal_index"],
        "entry_index": position["entry_index"],
        "exit_index": exit_index,
        "entry_time": position.get("entry_time"),
        "exit_time": exit_time,
        "exit_reason": reason,
    })
