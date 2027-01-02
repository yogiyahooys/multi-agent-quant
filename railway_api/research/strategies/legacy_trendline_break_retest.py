"""Frozen legacy TL1 implementation for same-data engine comparison.

Copied unchanged from master commit 87b920d4ce97d6d021ac4efa7597c30fd3b4ae38.
Do not use this module for new research; it exists only to reproduce the
pre-remediation baseline on an identical immutable candle sample.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass
class TrendlineTrade:
    side: str
    entry_index: int
    exit_index: int
    entry_price: float
    exit_price: float
    stop_price: float
    net_r: float
    costs_r: float
    exit_reason: str


def _pivot_lows(candles: list[dict], left: int, right: int) -> list[tuple[int, int]]:
    """Return (pivot index, confirmation index); no future data is exposed early."""
    result = []
    lows = [float(c["low"]) for c in candles]
    for p in range(left, len(candles) - right):
        window = lows[p-left:p+right+1]
        if lows[p] == min(window) and window.count(lows[p]) == 1:
            result.append((p, p + right))
    return result


def run_trendline_break_retest(
    candles: list[dict],
    fee_bps_per_side: float = 5.0,
    slippage_bps_per_side: float = 2.0,
    touch_tolerance_pct: float = 0.20,
    max_retest_bars: int = 48,
    max_holding_bars: int = 240,
    pivot_left: int = 2,
    pivot_right: int = 2,
) -> dict:
    """TSG short: confirmed rising support, close-break, underside retest.

    Discretionary source details are made explicit as test assumptions:
    wick pivots with two bars on each side, 0.20% touch tolerance, retest within
    48 bars, stop above retest high. The source gives no fixed TP; exits are
    stop, close back above trendline, or a 240-bar safety time limit.
    """
    if len(candles) < 30:
        return {"trade_count": 0, "trades": [], "warning": "Need at least 30 candles"}
    if fee_bps_per_side < 0 or slippage_bps_per_side < 0 or touch_tolerance_pct < 0:
        raise ValueError("Costs and tolerance cannot be negative")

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
                    line = None
                    recent_pivots = []
                    touch_count = 0
                elif i > last_touch + 3 and low <= line_price * (1 + tol) and low >= line_price * (1 - tol) and close >= line_price:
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
                if i > break_index and i <= retest_deadline:
                    if high >= line_price * (1 - tol) and close < line_price:
                        entry_i = i + 1
                        entry = float(candles[entry_i]["open"])
                        stop = high
                        risk = stop - entry
                        if risk > 0:
                            exit_i = min(n - 1, entry_i + max_holding_bars - 1)
                            exit_price = float(candles[exit_i]["close"])
                            reason = "time"
                            for j in range(entry_i, exit_i + 1):
                                bar_high = float(candles[j]["high"])
                                bar_close = float(candles[j]["close"])
                                dynamic_line = low1 + slope * (j - p1)
                                if bar_high >= stop:
                                    exit_i, exit_price, reason = j, stop, "stop"
                                    break
                                if bar_close > dynamic_line:
                                    exit_i, exit_price, reason = j, bar_close, "line_reclaim"
                                    break
                            gross_r = (entry - exit_price) / risk
                            rate = (fee_bps_per_side + slippage_bps_per_side) / 10000.0
                            costs_r = rate * (entry + exit_price) / risk
                            trades.append(TrendlineTrade("SHORT", entry_i, exit_i, entry, exit_price, stop, gross_r - costs_r, costs_r, reason))
                            i = exit_i + 1
                        phase = "build"
                        line = None
                        recent_pivots = []
                        touch_count = 0
                        continue
                elif i > retest_deadline:
                    phase = "build"
                    line = None
                    recent_pivots = []
                    touch_count = 0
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
        "win_rate_pct": round(100 * len(winners) / len(trades), 2) if trades else 0.0,
        "profit_factor": round(gross_profit / gross_loss, 4) if gross_loss else (None if not gross_profit else "inf"),
        "net_r": round(total, 4),
        "expectancy_r": round(total / len(trades), 4) if trades else 0.0,
        "max_drawdown_r": round(drawdown, 4),
        "costs_r": round(sum(t.costs_r for t in trades), 4),
        "exit_reasons": {k: sum(t.exit_reason == k for t in trades) for k in ("stop", "line_reclaim", "time")},
        "trades": [asdict(t) for t in trades],
        "assumptions": {
            "source_rule": "confirmed uptrend line; close below; wait for underside retest that closes below; stop above retest high; exit if price closes back above line",
            "swing_method": f"wick pivots {pivot_left} left / {pivot_right} right; pivot used only after confirmation",
            "touch_tolerance_pct": touch_tolerance_pct,
            "max_retest_bars": max_retest_bars,
            "max_holding_bars": max_holding_bars,
            "profit_target": "none specified by source; exit on stop, line reclaim, or safety time limit",
            "costs": "fee and slippage charged on both entry and exit",
        },
        "data_note": "Binance USD-M Futures is a proxy dataset, not an MT5 broker feed or XAUUSD history.",
    }
