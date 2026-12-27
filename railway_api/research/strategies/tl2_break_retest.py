from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Literal


@dataclass
class TL2Trade:
    side: str
    anchor_mode: str
    entry_index: int
    exit_index: int
    break_index: int
    retest_index: int
    entry_reference_price: float
    entry_fill_price: float
    exit_reference_price: float
    exit_fill_price: float
    stop_price: float
    reference_risk: float
    initial_risk: float
    gross_r: float
    fee_r: float
    slippage_r: float
    costs_r: float
    net_r: float
    exit_reason: str
    stop_gap: bool


def _anchor_values(candles: list[dict], anchor_mode: Literal["wick", "body"]) -> list[float]:
    if anchor_mode == "wick":
        return [float(c["low"]) for c in candles]
    if anchor_mode == "body":
        return [min(float(c["open"]), float(c["close"])) for c in candles]
    raise ValueError("anchor_mode must be 'wick' or 'body'")


def _confirmed_pivot_lows(
    candles: list[dict], anchor_mode: Literal["wick", "body"], left: int, right: int
) -> list[tuple[int, int]]:
    if left < 1 or right < 1:
        raise ValueError("pivot_left and pivot_right must be >= 1")
    values = _anchor_values(candles, anchor_mode)
    pivots = []
    for p in range(left, len(candles) - right):
        window = values[p-left:p+right+1]
        if values[p] == min(window) and window.count(values[p]) == 1:
            pivots.append((p, p + right))
    return pivots


def _validate_candles(candles: list[dict]) -> None:
    previous_time = None
    for i, candle in enumerate(candles):
        try:
            op, hi, lo, cl = (float(candle[k]) for k in ("open", "high", "low", "close"))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Invalid OHLC fields at candle {i}") from exc
        if not all(isfinite(x) and x > 0 for x in (op, hi, lo, cl)):
            raise ValueError(f"OHLC values must be finite and positive at candle {i}")
        if lo > min(op, cl) or hi < max(op, cl) or lo > hi:
            raise ValueError(f"Inconsistent OHLC range at candle {i}")
        if "time" in candle:
            t = candle["time"]
            if not isinstance(t, (int, float)) or not isfinite(float(t)):
                raise ValueError(f"Invalid timestamp at candle {i}")
            if previous_time is not None and t <= previous_time:
                raise ValueError("Candle timestamps must be strictly increasing and unique")
            previous_time = t


def run_tl2_break_retest(
    candles: list[dict],
    *,
    anchor_mode: Literal["wick", "body"] = "wick",
    fee_bps_per_side: float = 5.0,
    slippage_bps_per_side: float = 2.0,
    touch_tolerance_pct: float = 0.20,
    stop_buffer_bps: float = 1.0,
    pivot_left: int = 2,
    pivot_right: int = 2,
    min_stop_distance_pct: float = 0.0,
    min_stop_distance_abs: float = 0.0,
    max_retest_bars: int | None = None,
    max_holding_bars: int | None = None,
) -> dict:
    """TL2-A: TSG 2026 uptrend break/retest short, with explicit assumptions.

    Source rules: consistent wick/body line anchors; two points draw, third
    touch confirms; a close below breaks; wait for underside retest that closes
    below; stop beyond the retest wick high; close back above exits.
    The source does not specify pivot detection, entry fill, buffers, or time
    caps. This implementation makes those explicit and uses next-open fills.
    """
    if anchor_mode not in ("wick", "body"):
        raise ValueError("anchor_mode must be 'wick' or 'body'")
    if len(candles) < 30:
        return {"trade_count": 0, "trades": [], "warning": "Need at least 30 candles"}
    params = (
        fee_bps_per_side, slippage_bps_per_side, touch_tolerance_pct,
        stop_buffer_bps, min_stop_distance_pct, min_stop_distance_abs,
    )
    if not all(isfinite(x) for x in params) or min(params) < 0:
        raise ValueError("Costs, tolerance and stop parameters must be finite and nonnegative")
    if pivot_left < 1 or pivot_right < 1:
        raise ValueError("pivot_left and pivot_right must be >= 1")
    if max_retest_bars is not None and max_retest_bars < 1:
        raise ValueError("max_retest_bars must be >= 1 or None")
    if max_holding_bars is not None and max_holding_bars < 1:
        raise ValueError("max_holding_bars must be >= 1 or None")
    _validate_candles(candles)

    fee_rate = fee_bps_per_side / 10000.0
    slip_rate = slippage_bps_per_side / 10000.0
    tol = touch_tolerance_pct / 100.0
    anchor_lows = _anchor_values(candles, anchor_mode)
    pivot_by_confirmation = {
        confirm: pivot for pivot, confirm in _confirmed_pivot_lows(
            candles, anchor_mode, pivot_left, pivot_right
        )
    }

    recent_pivots: list[int] = []
    line: tuple[int, float, float] | None = None
    touch_count = 0
    last_touch = -10**9
    phase = "build"
    break_index = -1
    retest_deadline: int | None = None
    trades: list[TL2Trade] = []
    skipped = {
        "invalid_risk": 0,
        "below_min_stop_distance": 0,
    }
    i = 0
    n = len(candles)

    while i < n - 1:
        if i in pivot_by_confirmation and phase == "build":
            p = pivot_by_confirmation[i]
            recent_pivots.append(p)
            recent_pivots = recent_pivots[-2:]
            if len(recent_pivots) == 2:
                p1, p2 = recent_pivots
                v1, v2 = anchor_lows[p1], anchor_lows[p2]
                if p2 > p1 and v2 > v1:
                    slope = (v2 - v1) / (p2 - p1)
                    line = (p1, v1, slope)
                    touch_count = 2
                    last_touch = i

        if line is not None:
            p1, anchor1, slope = line
            line_price = anchor1 + slope * (i - p1)
            close = float(candles[i]["close"])
            wick_low = float(candles[i]["low"])
            wick_high = float(candles[i]["high"])
            touch_low = anchor_lows[i]

            if phase == "build":
                if close < line_price:
                    # A close through an unconfirmed line is not a valid third touch.
                    line, recent_pivots, touch_count = None, [], 0
                elif (
                    i > last_touch
                    and abs(touch_low - line_price) <= line_price * tol
                    and close >= line_price
                ):
                    touch_count += 1
                    last_touch = i
                    if touch_count >= 3:
                        phase = "confirmed"
            elif phase == "confirmed":
                if close < line_price:
                    phase = "broken"
                    break_index = i
                    retest_deadline = (
                        i + max_retest_bars if max_retest_bars is not None else None
                    )
            elif phase == "broken":
                # A close back above before entry is a failed break; retain the
                # confirmed line and wait for a fresh close-break.
                if close > line_price:
                    phase, break_index, retest_deadline = "confirmed", -1, None
                elif retest_deadline is not None and i > retest_deadline:
                    phase, break_index, retest_deadline = "confirmed", -1, None
                elif break_index < i:
                    retest_high = (
                        wick_high if anchor_mode == "wick"
                        else max(float(candles[i]["open"]), close)
                    )
                    in_retest_zone = (
                        line_price * (1.0 - tol) <= retest_high
                        <= line_price * (1.0 + tol)
                    )
                    if in_retest_zone and close < line_price:
                        entry_i = i + 1
                        entry_ref = float(candles[entry_i]["open"])
                        entry_fill = entry_ref * (1.0 - slip_rate)
                        stop = wick_high * (1.0 + stop_buffer_bps / 10000.0)
                        reference_risk = stop - entry_ref
                        initial_risk = stop - entry_fill
                        min_required = max(
                            min_stop_distance_abs,
                            entry_ref * min_stop_distance_pct / 100.0,
                        )
                        if (
                            not isfinite(reference_risk) or reference_risk <= 0
                            or not isfinite(initial_risk) or initial_risk <= 0
                        ):
                            skipped["invalid_risk"] += 1
                        elif reference_risk < min_required:
                            skipped["below_min_stop_distance"] += 1
                        else:
                            last_i = (
                                min(n - 1, entry_i + max_holding_bars - 1)
                                if max_holding_bars is not None else n - 1
                            )
                            exit_i = last_i
                            exit_ref = float(candles[last_i]["close"])
                            reason = "time" if max_holding_bars is not None else "end_of_data"
                            stop_gap = False
                            j = entry_i
                            while j <= last_i:
                                bar = candles[j]
                                op, hi, bar_close = (
                                    float(bar[k]) for k in ("open", "high", "close")
                                )
                                if j > entry_i and op >= stop:
                                    exit_i, exit_ref, reason, stop_gap = j, op, "stop", True
                                    break
                                if hi >= stop:
                                    exit_i, exit_ref, reason = j, stop, "stop"
                                    break
                                dynamic_line = anchor1 + slope * (j - p1)
                                if bar_close > dynamic_line:
                                    if j + 1 <= last_i:
                                        next_open = float(candles[j + 1]["open"])
                                        exit_i, exit_ref = j + 1, next_open
                                        if next_open >= stop:
                                            reason, stop_gap = "stop", True
                                        else:
                                            reason = "line_reclaim"
                                    else:
                                        exit_i, exit_ref, reason = j, bar_close, "end_of_data"
                                    break
                                j += 1

                            exit_fill = exit_ref * (1.0 + slip_rate)
                            gross_r = (entry_ref - exit_ref) / initial_risk
                            slippage_r = (
                                abs(entry_fill - entry_ref) + abs(exit_fill - exit_ref)
                            ) / initial_risk
                            fee_r = fee_rate * (entry_fill + exit_fill) / initial_risk
                            costs_r = fee_r + slippage_r
                            net_r = gross_r - costs_r
                            trades.append(TL2Trade(
                                "SHORT", anchor_mode, entry_i, exit_i, break_index, i,
                                entry_ref, entry_fill, exit_ref, exit_fill, stop,
                                reference_risk, initial_risk, gross_r, fee_r,
                                slippage_r, costs_r, net_r, reason, stop_gap,
                            ))
                            i = exit_i + 1

                        phase, line, recent_pivots, touch_count = "build", None, [], 0
                        continue
                elif retest_deadline is not None and i > retest_deadline:
                    phase, line, recent_pivots, touch_count = "build", None, [], 0
        i += 1

    winners = [t for t in trades if t.net_r > 0]
    losers = [t for t in trades if t.net_r < 0]
    net = sum(t.net_r for t in trades)
    equity = peak = drawdown = 0.0
    for trade in trades:
        equity += trade.net_r
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    gross_profit = sum(t.net_r for t in winners)
    gross_loss = abs(sum(t.net_r for t in losers))
    return {
        "strategy": "TL2-A",
        "anchor_mode": anchor_mode,
        "trade_count": len(trades),
        "skipped_signals": skipped,
        "win_rate_pct": round(100 * len(winners) / len(trades), 2) if trades else 0.0,
        "profit_factor": round(gross_profit / gross_loss, 4) if gross_loss else (None if not gross_profit else "inf"),
        "net_r": round(net, 4),
        "expectancy_r": round(net / len(trades), 4) if trades else 0.0,
        "max_drawdown_r": round(drawdown, 4),
        "fee_r": round(sum(t.fee_r for t in trades), 4),
        "slippage_r": round(sum(t.slippage_r for t in trades), 4),
        "costs_r": round(sum(t.costs_r for t in trades), 4),
        "stop_gap_count": sum(t.stop_gap for t in trades),
        "exit_reasons": {
            reason: sum(t.exit_reason == reason for t in trades)
            for reason in ("stop", "line_reclaim", "time", "end_of_data")
        },
        "trades": [asdict(t) for t in trades],
        "assumptions": {
            "source_rule": "two points draw; third touch confirms; close below breaks; underside retest closes below; stop above retest wick; close back above exits",
            "anchor_mode": anchor_mode,
            "pivot_method": f"strict local lows {pivot_left} left / {pivot_right} right; only used after right-side confirmation",
            "touch_tolerance_pct": touch_tolerance_pct,
            "stop_buffer_bps": stop_buffer_bps,
            "max_retest_bars": max_retest_bars,
            "max_holding_bars": max_holding_bars,
            "entry": "next candle open after retest close",
            "exit": "next candle open after close back above projected line",
            "cost_model": "adverse entry/exit fills; fees on fill notional; slippage separate; funding not included",
            "source_limitations": "the article does not specify pivot algorithm, entry fill, tolerance beyond its example, stop buffer, retest timeout or holding cap",
        },
        "data_note": "Binance USD-M Futures candles are valid only for Binance instruments; not MT5 broker history or XAUUSD.",
    }
