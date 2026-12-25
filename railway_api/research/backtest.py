from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Sequence


@dataclass(frozen=True)
class Trade:
    side: str
    entry_index: int
    exit_index: int
    entry_price: float
    exit_price: float
    initial_risk: float
    gross_r: float
    costs_r: float
    net_r: float
    exit_reason: str


def run_backtest(
    candles: Sequence[dict],
    signals: Sequence[int],
    stop_distances: Sequence[float],
    target_distances: Sequence[float],
    fee_bps_per_side: float = 5.0,
    slippage_bps_per_side: float = 2.0,
    max_holding_bars: int = 96,
) -> dict:
    """One-position-at-a-time backtest.

    A signal is known only at candle close and enters at the next candle open.
    Stops/targets are checked against subsequent candle high/low; if both are
    touched in one candle, stop wins (conservative assumption). Distances are
    fixed at signal time. Costs are charged on entry and exit notional.
    """
    n = len(candles)
    if not (len(signals) == len(stop_distances) == len(target_distances) == n):
        raise ValueError("candles, signals, stop_distances and target_distances must have equal lengths")
    if fee_bps_per_side < 0 or slippage_bps_per_side < 0 or max_holding_bars < 1:
        raise ValueError("Invalid cost or holding-period parameter")

    trades: list[Trade] = []
    equity = 0.0
    peak = 0.0
    max_drawdown = 0.0
    i = 0

    while i < n - 1:
        side_signal = int(signals[i])
        if side_signal not in (-1, 0, 1):
            raise ValueError("Signals must be -1, 0 or 1")
        if side_signal == 0:
            i += 1
            continue

        entry_i = i + 1
        entry = float(candles[entry_i]["open"])
        stop_dist = float(stop_distances[i])
        target_dist = float(target_distances[i])
        if not all(isfinite(x) for x in (entry, stop_dist, target_dist)) or entry <= 0 or stop_dist <= 0 or target_dist <= 0:
            i += 1
            continue

        side = "LONG" if side_signal == 1 else "SHORT"
        stop = entry - stop_dist if side_signal == 1 else entry + stop_dist
        target = entry + target_dist if side_signal == 1 else entry - target_dist
        exit_i = min(n - 1, entry_i + max_holding_bars - 1)
        exit_price = float(candles[exit_i]["close"])
        reason = "time"

        for j in range(entry_i, exit_i + 1):
            high = float(candles[j]["high"])
            low = float(candles[j]["low"])
            stop_hit = low <= stop if side_signal == 1 else high >= stop
            target_hit = high >= target if side_signal == 1 else low <= target
            if stop_hit:
                exit_i, exit_price, reason = j, stop, "stop"
                break
            if target_hit:
                exit_i, exit_price, reason = j, target, "target"
                break

        gross_r = ((exit_price - entry) * side_signal) / stop_dist
        cost_rate = (fee_bps_per_side + slippage_bps_per_side) / 10000.0
        costs_r = cost_rate * (entry + exit_price) / stop_dist
        net_r = gross_r - costs_r
        trade = Trade(side, entry_i, exit_i, entry, exit_price, stop_dist, gross_r, costs_r, net_r, reason)
        trades.append(trade)

        equity += net_r
        peak = max(peak, equity)
        max_drawdown = max(max_drawdown, peak - equity)
        i = exit_i + 1

    wins = [t for t in trades if t.net_r > 0]
    losses = [t for t in trades if t.net_r < 0]
    gross_profit = sum(t.net_r for t in wins)
    gross_loss = abs(sum(t.net_r for t in losses))
    net = sum(t.net_r for t in trades)
    return {
        "trade_count": len(trades),
        "win_rate_pct": round(100 * len(wins) / len(trades), 2) if trades else 0.0,
        "profit_factor": round(gross_profit / gross_loss, 4) if gross_loss else (None if gross_profit == 0 else "inf"),
        "net_r": round(net, 4),
        "expectancy_r": round(net / len(trades), 4) if trades else 0.0,
        "max_drawdown_r": round(max_drawdown, 4),
        "costs_r": round(sum(t.costs_r for t in trades), 4),
        "exit_reasons": {reason: sum(t.exit_reason == reason for t in trades) for reason in ("stop", "target", "time")},
        "trades": [asdict(t) for t in trades],
        "assumptions": {
            "signal_timing": "signal at close, entry at next candle open",
            "same_bar_stop_and_target": "stop first",
            "fee_bps_per_side": fee_bps_per_side,
            "slippage_bps_per_side": slippage_bps_per_side,
            "max_holding_bars": max_holding_bars,
        },
    }
