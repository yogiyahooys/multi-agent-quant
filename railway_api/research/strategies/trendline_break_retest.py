from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite


@dataclass
class TrendlineTrade:
    side: str
    entry_index: int
    exit_index: int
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


def _pivot_lows(candles: list[dict], left: int, right: int) -> list[tuple[int, int]]:
    """Return (pivot index, confirmation index); never expose a pivot early."""
    if left < 1 or right < 1:
        raise ValueError("pivot_left and pivot_right must be >= 1")
    lows = [float(c["low"]) for c in candles]
    result = []
    for p in range(left, len(candles) - right):
        window = lows[p-left:p+right+1]
        if lows[p] == min(window) and window.count(lows[p]) == 1:
            result.append((p, p + right))
    return result


def _validate_candles(candles: list[dict]) -> None:
    previous_time = None
    for index, candle in enumerate(candles):
        try:
            op, hi, lo, cl = (float(candle[k]) for k in ("open", "high", "low", "close"))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Invalid OHLC fields at candle {index}") from exc
        if not all(isfinite(x) and x > 0 for x in (op, hi, lo, cl)):
            raise ValueError(f"OHLC values must be finite and positive at candle {index}")
        if lo > min(op, cl) or hi < max(op, cl) or lo > hi:
            raise ValueError(f"Inconsistent OHLC range at candle {index}")
        if "time" in candle:
            t = candle["time"]
            if not isinstance(t, (int, float)) or not isfinite(float(t)):
                raise ValueError(f"Invalid timestamp at candle {index}")
            if previous_time is not None and t <= previous_time:
                raise ValueError("Candle timestamps must be strictly increasing and unique")
            previous_time = t


def run_trendline_break_retest(
    candles: list[dict],
    fee_bps_per_side: float = 5.0,
    slippage_bps_per_side: float = 2.0,
    touch_tolerance_pct: float = 0.20,
    max_retest_bars: int = 48,
    max_holding_bars: int = 240,
    pivot_left: int = 2,
    pivot_right: int = 2,
    min_stop_distance_pct: float = 0.0,
    min_stop_distance_abs: float = 0.0,
) -> dict:
    """TSG short: confirmed rising support, close-break, underside retest.

    Source-faithful signal sequence with explicit mechanical assumptions:
    wick pivots, 0.20% touch tolerance, max 48-bar retest window, stop above
    retest high, next-open entry, no fixed TP. Stops gap-fill at the worse
    opening price. Fees and slippage are applied to simulated fills separately.
    """
    if len(candles) < 30:
        return {"trade_count": 0, "trades": [], "warning": "Need at least 30 candles"}
    params = (fee_bps_per_side, slippage_bps_per_side, touch_tolerance_pct,
              min_stop_distance_pct, min_stop_distance_abs)
    if not all(isfinite(x) for x in params) or min(params) < 0:
        raise ValueError("Costs, tolerance and minimum stop distances must be finite and nonnegative")
    if max_retest_bars < 1 or max_holding_bars < 1 or pivot_left < 1 or pivot_right < 1:
        raise ValueError("Invalid lookback or holding-period parameter")
    _validate_candles(candles)

    fee_rate = fee_bps_per_side / 10000.0
    slip_rate = slippage_bps_per_side / 10000.0
    pivots = _pivot_lows(candles, pivot_left, pivot_right)
    pivot_by_confirmation = {confirm: p for p, confirm in pivots}
    recent_pivots: list[int] = []
    line = None
    touch_count = 0
    last_touch = -10**9
    phase = "build"
    break_index = -1
    retest_deadline = -1
    trades: list[TrendlineTrade] = []
    skipped = {"invalid_risk": 0, "below_min_stop_distance": 0}
    i = 0
    n = len(candles)

    while i < n - 1:
        if i in pivot_by_confirmation and phase == "build":
            p = pivot_by_confirmation[i]
            recent_pivots.append(p)
            recent_pivots = recent_pivots[-2:]
            if len(recent_pivots) == 2:
                p1, p2 = recent_pivots
                low1, low2 = float(candles[p1]["low"]), float(candles[p2]["low"])
                if p2 > p1 and low2 > low1:
                    slope = (low2 - low1) / (p2 - p1)
                    line = (p1, low1, slope)
                    touch_count = 2
                    last_touch = i

        if line is not None:
            p1, low1, slope = line
            line_price = low1 + slope * (i - p1)
            close = float(candles[i]["close"])
            high = float(candles[i]["high"])
            low = float(candles[i]["low"])
            tol = touch_tolerance_pct / 100.0

            if phase == "build":
                if low < line_price * (1 - tol) and close < line_price:
                    line, recent_pivots, touch_count = None, [], 0
                elif (i > last_touch + 3 and
                      low <= line_price * (1 + tol) and
                      low >= line_price * (1 - tol) and close >= line_price):
                    touch_count += 1
                    last_touch = i
                    if touch_count >= 3:
                        phase = "confirmed"
            elif phase == "confirmed":
                if close < line_price:
                    phase = "broken"
                    break_index = i
                    retest_deadline = i + max_retest_bars
            elif phase == "broken":
                if break_index < i <= retest_deadline:
                    if high >= line_price * (1 - tol) and close < line_price:
                        entry_i = i + 1
                        entry_ref = float(candles[entry_i]["open"])
                        entry_fill = entry_ref * (1.0 - slip_rate)  # short entry is a sell
                        stop = high
                        reference_risk = stop - entry_ref
                        risk = stop - entry_fill
                        min_required = max(min_stop_distance_abs,
                                           entry_ref * min_stop_distance_pct / 100.0)
                        # Slippage must never manufacture a valid setup when the
                        # strategy's stop is at/inside the reference entry price.
                        if (not isfinite(reference_risk) or reference_risk <= 0 or
                                not isfinite(risk) or risk <= 0):
                            skipped["invalid_risk"] += 1
                        elif reference_risk < min_required:
                            skipped["below_min_stop_distance"] += 1
                        else:
                            last_i = min(n - 1, entry_i + max_holding_bars - 1)
                            exit_i = last_i
                            exit_ref = float(candles[last_i]["close"])
                            reason = "time"
                            stop_gap = False
                            j = entry_i
                            while j <= last_i:
                                bar = candles[j]
                                op, bar_high, bar_close = (float(bar[k]) for k in ("open", "high", "close"))
                                if j > entry_i and op >= stop:
                                    exit_i, exit_ref, reason, stop_gap = j, op, "stop", True
                                    break
                                if bar_high >= stop:
                                    exit_i, exit_ref, reason = j, stop, "stop"
                                    break
                                dynamic_line = low1 + slope * (j - p1)
                                if bar_close > dynamic_line:
                                    if j + 1 <= last_i:
                                        next_open = float(candles[j + 1]["open"])
                                        exit_i, exit_ref = j + 1, next_open
                                        if next_open >= stop:
                                            reason, stop_gap = "stop", True
                                        else:
                                            reason = "line_reclaim"
                                    else:
                                        exit_i, exit_ref, reason = j, bar_close, "time"
                                    break
                                j += 1

                            exit_fill = exit_ref * (1.0 + slip_rate)  # short exit is a buy
                            gross_r = (entry_ref - exit_ref) / risk
                            slippage_r = (abs(entry_fill - entry_ref) + abs(exit_fill - exit_ref)) / risk
                            fee_r = fee_rate * (entry_fill + exit_fill) / risk
                            costs_r = fee_r + slippage_r
                            net_r = gross_r - costs_r
                            trades.append(TrendlineTrade(
                                "SHORT", entry_i, exit_i, entry_ref, entry_fill,
                                exit_ref, exit_fill, stop, reference_risk, risk, gross_r, fee_r,
                                slippage_r, costs_r, net_r, reason, stop_gap
                            ))
                            i = exit_i + 1

                        phase, line, recent_pivots, touch_count = "build", None, [], 0
                        continue
                elif i > retest_deadline:
                    phase, line, recent_pivots, touch_count = "build", None, [], 0
        i += 1

    winners = [t for t in trades if t.net_r > 0]
    losers = [t for t in trades if t.net_r < 0]
    total = sum(t.net_r for t in trades)
    equity = peak = drawdown = 0.0
    for trade in trades:
        equity += trade.net_r
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    gross_profit = sum(t.net_r for t in winners)
    gross_loss = abs(sum(t.net_r for t in losers))
    return {
        "trade_count": len(trades),
        "skipped_signals": skipped,
        "win_rate_pct": round(100 * len(winners) / len(trades), 2) if trades else 0.0,
        "profit_factor": round(gross_profit / gross_loss, 4) if gross_loss else (None if not gross_profit else "inf"),
        "net_r": round(total, 4),
        "expectancy_r": round(total / len(trades), 4) if trades else 0.0,
        "max_drawdown_r": round(drawdown, 4),
        "fee_r": round(sum(t.fee_r for t in trades), 4),
        "slippage_r": round(sum(t.slippage_r for t in trades), 4),
        "costs_r": round(sum(t.costs_r for t in trades), 4),
        "stop_gap_count": sum(t.stop_gap for t in trades),
        "exit_reasons": {k: sum(t.exit_reason == k for t in trades) for k in ("stop", "line_reclaim", "time")},
        "trades": [asdict(t) for t in trades],
        "assumptions": {
            "source_rule": "confirmed uptrend line; close below; wait for underside retest that closes below; stop above retest high; exit if price closes back above line",
            "swing_method": f"wick pivots {pivot_left} left / {pivot_right} right; pivot used only after confirmation",
            "touch_tolerance_pct": touch_tolerance_pct,
            "max_retest_bars": max_retest_bars,
            "max_holding_bars": max_holding_bars,
            "min_stop_distance_pct": min_stop_distance_pct,
            "min_stop_distance_abs": min_stop_distance_abs,
            "profit_target": "none specified by source; exit on stop, line reclaim, or safety time limit",
            "cost_model": "adverse entry/exit fills; fees on fill notional; stop gaps fill at open; funding not included",
        },
        "data_note": "Binance USD-M Futures is a proxy dataset, not an MT5 broker feed or XAUUSD history.",
    }
