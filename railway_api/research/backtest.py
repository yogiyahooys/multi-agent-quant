from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Sequence


@dataclass(frozen=True)
class Trade:
    side: str
    entry_index: int
    exit_index: int
    entry_reference_price: float
    entry_fill_price: float
    exit_reference_price: float
    exit_fill_price: float
    stop_price: float
    initial_risk: float
    gross_r: float
    fee_r: float
    slippage_r: float
    costs_r: float
    net_r: float
    exit_reason: str
    stop_gap: bool


def _validate_candles(candles: Sequence[dict]) -> None:
    previous_time = None
    for index, candle in enumerate(candles):
        try:
            o, h, l, c = (float(candle[k]) for k in ("open", "high", "low", "close"))
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Invalid OHLC fields at candle {index}") from exc
        if not all(isfinite(x) and x > 0 for x in (o, h, l, c)):
            raise ValueError(f"OHLC values must be finite and positive at candle {index}")
        if l > min(o, c) or h < max(o, c) or l > h:
            raise ValueError(f"Inconsistent OHLC range at candle {index}")
        if "time" in candle:
            t = candle["time"]
            if not isinstance(t, (int, float)) or not isfinite(float(t)):
                raise ValueError(f"Invalid timestamp at candle {index}")
            if previous_time is not None and t <= previous_time:
                raise ValueError("Candle timestamps must be strictly increasing and unique")
            previous_time = t


def _adverse_fill(reference_price: float, side_signal: int, is_entry: bool, slippage_rate: float) -> float:
    # A buy pays up; a sell receives less. LONG entry/SHORT exit are buys.
    is_buy = (side_signal == 1 and is_entry) or (side_signal == -1 and not is_entry)
    return reference_price * (1.0 + slippage_rate if is_buy else 1.0 - slippage_rate)


def run_backtest(
    candles: Sequence[dict],
    signals: Sequence[int],
    stop_distances: Sequence[float],
    target_distances: Sequence[float],
    fee_bps_per_side: float = 5.0,
    slippage_bps_per_side: float = 2.0,
    max_holding_bars: int = 96,
) -> dict:
    """One-position-at-a-time OHLC backtest with explicit adverse fills.

    Signals are known at candle close; entry is next candle open. The stop and
    target are anchored to the signal's next-open reference price. Stop gaps
    fill at the worse of the stop and opening price. Same-bar stop/target
    ambiguity resolves stop-first. R is normalized by actual entry-fill to
    stop distance. Fees are charged on simulated fill notionals; slippage is
    measured from reference prices and is not double-counted in gross P&L.
    """
    n = len(candles)
    if not (len(signals) == len(stop_distances) == len(target_distances) == n):
        raise ValueError("candles, signals, stop_distances and target_distances must have equal lengths")
    if not isfinite(fee_bps_per_side) or not isfinite(slippage_bps_per_side) or fee_bps_per_side < 0 or slippage_bps_per_side < 0 or max_holding_bars < 1:
        raise ValueError("Invalid cost or holding-period parameter")
    _validate_candles(candles)

    fee_rate = fee_bps_per_side / 10000.0
    slip_rate = slippage_bps_per_side / 10000.0
    trades: list[Trade] = []
    skipped = {"invalid_signal": 0, "invalid_distance_or_price": 0, "nonpositive_filled_risk": 0}
    equity = peak = max_drawdown = 0.0
    i = 0

    while i < n - 1:
        try:
            raw_signal = float(signals[i])
            if not isfinite(raw_signal) or raw_signal not in (-1.0, 0.0, 1.0):
                raise ValueError("signal must be exactly -1, 0 or 1")
            side_signal = int(raw_signal)
        except (ValueError, TypeError, OverflowError):
            skipped["invalid_signal"] += 1
            i += 1
            continue
        if side_signal == 0:
            i += 1
            continue

        entry_i = i + 1
        try:
            entry_ref = float(candles[entry_i]["open"])
            stop_dist = float(stop_distances[i])
            target_dist = float(target_distances[i])
        except (KeyError, TypeError, ValueError, OverflowError):
            skipped["invalid_distance_or_price"] += 1
            i += 1
            continue
        if not all(isfinite(x) for x in (entry_ref, stop_dist, target_dist)) or entry_ref <= 0 or stop_dist <= 0 or target_dist <= 0:
            skipped["invalid_distance_or_price"] += 1
            i += 1
            continue

        entry_fill = _adverse_fill(entry_ref, side_signal, True, slip_rate)
        stop = entry_ref - stop_dist if side_signal == 1 else entry_ref + stop_dist
        target = entry_ref + target_dist if side_signal == 1 else entry_ref - target_dist
        initial_risk = abs(entry_fill - stop)
        if not isfinite(initial_risk) or initial_risk <= 0 or (side_signal == 1 and stop >= entry_fill) or (side_signal == -1 and stop <= entry_fill):
            skipped["nonpositive_filled_risk"] += 1
            i += 1
            continue

        last_i = min(n - 1, entry_i + max_holding_bars - 1)
        exit_i = last_i
        exit_ref = float(candles[last_i]["close"])
        reason = "time"
        stop_gap = False

        for j in range(entry_i, last_i + 1):
            bar = candles[j]
            op, hi, lo = float(bar["open"]), float(bar["high"]), float(bar["low"])
            if side_signal == 1:
                gap_stop = j > entry_i and op <= stop
                stop_hit = lo <= stop
                target_hit = hi >= target
            else:
                gap_stop = j > entry_i and op >= stop
                stop_hit = hi >= stop
                target_hit = lo <= target
            if stop_hit:
                exit_i = j
                exit_ref = op if gap_stop else stop
                reason = "stop"
                stop_gap = gap_stop
                break
            if target_hit:
                # Conservative limit fill: do not assume price improvement on a gap.
                exit_i, exit_ref, reason = j, target, "target"
                break

        exit_fill = _adverse_fill(exit_ref, side_signal, False, slip_rate)
        gross_r = ((exit_ref - entry_ref) * side_signal) / initial_risk
        slippage_r = (abs(entry_fill - entry_ref) + abs(exit_fill - exit_ref)) / initial_risk
        fee_r = fee_rate * (entry_fill + exit_fill) / initial_risk
        costs_r = fee_r + slippage_r
        net_r = gross_r - costs_r

        trade = Trade(
            "LONG" if side_signal == 1 else "SHORT", entry_i, exit_i,
            entry_ref, entry_fill, exit_ref, exit_fill, stop, initial_risk,
            gross_r, fee_r, slippage_r, costs_r, net_r, reason, stop_gap,
        )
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
        "skipped_signals": skipped,
        "win_rate_pct": round(100 * len(wins) / len(trades), 2) if trades else 0.0,
        "profit_factor": round(gross_profit / gross_loss, 4) if gross_loss else (None if gross_profit == 0 else "inf"),
        "net_r": round(net, 4),
        "expectancy_r": round(net / len(trades), 4) if trades else 0.0,
        "max_drawdown_r": round(max_drawdown, 4),
        "fee_r": round(sum(t.fee_r for t in trades), 4),
        "slippage_r": round(sum(t.slippage_r for t in trades), 4),
        "costs_r": round(sum(t.costs_r for t in trades), 4),
        "stop_gap_count": sum(t.stop_gap for t in trades),
        "exit_reasons": {reason: sum(t.exit_reason == reason for t in trades) for reason in ("stop", "target", "time")},
        "trades": [asdict(t) for t in trades],
        "assumptions": {
            "signal_timing": "signal at close, entry at next candle open",
            "same_bar_stop_and_target": "stop first",
            "stop_gap_fill": "opening price when worse than stop, then adverse slippage",
            "target_gap_fill": "target price; no assumed price improvement",
            "fee_bps_per_side": fee_bps_per_side,
            "slippage_bps_per_side": slippage_bps_per_side,
            "max_holding_bars": max_holding_bars,
            "funding": "not included; this engine is not fully costed for perpetual futures",
        },
    }
