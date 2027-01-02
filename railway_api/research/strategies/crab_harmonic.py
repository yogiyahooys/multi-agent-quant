from __future__ import annotations

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Literal


@dataclass(frozen=True)
class Pivot:
    index: int
    confirmation_index: int
    kind: Literal["H", "L"]
    price: float


@dataclass(frozen=True)
class CrabPattern:
    side: Literal["SHORT", "LONG"]
    x: Pivot
    a: Pivot
    b: Pivot
    c: Pivot
    xa: float
    ab: float
    bc: float
    ratio_ab_xa: float
    ratio_bc_ab: float
    confirmation_index: int


@dataclass(frozen=True)
class CrabTrade:
    side: str
    x_index: int
    a_index: int
    b_index: int
    c_index: int
    c_confirmation_index: int
    signal_index: int
    entry_index: int
    exit_index: int
    entry_reference_price: float
    entry_fill_price: float
    d_entry_reference: float
    stop_price: float
    target_price: float
    exit_reference_price: float
    exit_fill_price: float
    reference_risk: float
    initial_risk: float
    ratio_ab_xa: float
    ratio_bc_ab: float
    ratio_cd_ab: float
    ratio_d_xa: float
    gross_r: float
    fee_r: float
    slippage_r: float
    costs_r: float
    net_r: float
    exit_reason: str
    stop_gap: bool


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


def _confirmed_pivots(
    candles: list[dict], left: int = 2, right: int = 2
) -> list[Pivot]:
    """Return pivots with their availability time; a pivot is not usable early."""
    if left < 1 or right < 1:
        raise ValueError("pivot_left and pivot_right must be >= 1")
    highs = [float(c["high"]) for c in candles]
    lows = [float(c["low"]) for c in candles]
    events: list[Pivot] = []
    for p in range(left, len(candles) - right):
        hi_window = highs[p-left:p+right+1]
        lo_window = lows[p-left:p+right+1]
        is_high = highs[p] == max(hi_window) and hi_window.count(highs[p]) == 1
        is_low = lows[p] == min(lo_window) and lo_window.count(lows[p]) == 1
        # Outside bars with both a unique high and low have ambiguous swing order.
        if is_high == is_low:
            continue
        events.append(Pivot(p, p + right, "H" if is_high else "L",
                            highs[p] if is_high else lows[p]))
    return sorted(events, key=lambda p: (p.confirmation_index, p.index))


def _within_range(value: float, low: float, high: float, tolerance: float) -> bool:
    return low * (1.0 - tolerance) <= value <= high * (1.0 + tolerance)


def _within_level(value: float, level: float, tolerance: float) -> bool:
    return abs(value - level) <= level * tolerance


def _confirmed_patterns(
    candles: list[dict],
    pivot_left: int,
    pivot_right: int,
    ratio_tolerance: float,
) -> list[CrabPattern]:
    """Build X-A-B-C candidates causally, only when C is confirmed."""
    events = _confirmed_pivots(candles, pivot_left, pivot_right)
    by_confirmation: dict[int, list[Pivot]] = {}
    for event in events:
        by_confirmation.setdefault(event.confirmation_index, []).append(event)

    swings: list[Pivot] = []
    patterns: list[CrabPattern] = []
    seen: set[tuple[str, int, int, int, int]] = set()

    for current in range(len(candles)):
        for event in by_confirmation.get(current, []):
            changed = True
            if swings and event.kind == swings[-1].kind:
                previous = swings[-1]
                more_extreme = (
                    event.price > previous.price if event.kind == "H"
                    else event.price < previous.price
                )
                if more_extreme:
                    swings[-1] = event
                else:
                    changed = False
            else:
                swings.append(event)

            if not changed or len(swings) < 4:
                continue
            x, a, b, c = swings[-4:]
            if not (x.index < a.index < b.index < c.index):
                continue

            kinds = (x.kind, a.kind, b.kind, c.kind)
            if kinds == ("L", "H", "L", "H"):
                side: Literal["SHORT", "LONG"] = "SHORT"
                xa, ab, bc = a.price - x.price, a.price - b.price, c.price - b.price
            elif kinds == ("H", "L", "H", "L"):
                side = "LONG"
                xa, ab, bc = x.price - a.price, b.price - a.price, b.price - c.price
            else:
                continue

            if min(xa, ab, bc) <= 0:
                continue
            ratio_ab_xa = ab / xa
            ratio_bc_ab = bc / ab
            if not _within_range(ratio_ab_xa, 0.382, 0.618, ratio_tolerance):
                continue
            if not _within_range(ratio_bc_ab, 0.382, 0.886, ratio_tolerance):
                continue

            key = (side, x.index, a.index, b.index, c.index)
            if key in seen:
                continue
            seen.add(key)
            patterns.append(CrabPattern(
                side, x, a, b, c, xa, ab, bc,
                ratio_ab_xa, ratio_bc_ab, current,
            ))
    return patterns


def _pattern_prz(pattern: CrabPattern) -> tuple[float, float, float, float]:
    """Return D-entry boundary, initial stop, TP1 and TP2 reference prices."""
    if pattern.side == "SHORT":
        d_entry = pattern.c.price + 2.24 * pattern.ab
        stop = pattern.c.price + 3.618 * pattern.ab
        tp1 = d_entry - 0.618 * (d_entry - pattern.c.price)
        tp2 = pattern.a.price
    else:
        d_entry = pattern.c.price - 2.24 * pattern.ab
        stop = pattern.c.price - 3.618 * pattern.ab
        tp1 = d_entry + 0.618 * (pattern.c.price - d_entry)
        tp2 = pattern.a.price
    return d_entry, stop, tp1, tp2


def run_crab_harmonic(
    candles: list[dict],
    *,
    take_profit_mode: Literal["tp1", "tp2"] = "tp1",
    pivot_left: int = 2,
    pivot_right: int = 2,
    ratio_tolerance: float = 0.03,
    require_xa_1618_confluence: bool = False,
    fee_bps_per_side: float = 5.0,
    slippage_bps_per_side: float = 2.0,
    min_stop_distance_pct: float = 0.0,
    min_stop_distance_abs: float = 0.0,
    max_pattern_bars: int | None = None,
    max_holding_bars: int | None = None,
) -> dict:
    """CRAB-A: confirmed X-A-B-C, enter at first 2.24 AB PRZ touch.

    This is a mechanical baseline, not a claim that TSG specifies pivot
    detection, ratio tolerance, next-open fill, or time limits. The source's
    stop-to-D/trailing instruction is not included in this fixed-stop baseline.
    TP1 and TP2 are run as separate full-exit variants; no partial allocation
    is invented. Stop wins if stop and target are both touched in one OHLC bar.
    """
    if take_profit_mode not in ("tp1", "tp2"):
        raise ValueError("take_profit_mode must be 'tp1' or 'tp2'")
    if len(candles) < 30:
        return {"trade_count": 0, "trades": [], "warning": "Need at least 30 candles"}
    numeric = (
        ratio_tolerance, fee_bps_per_side, slippage_bps_per_side,
        min_stop_distance_pct, min_stop_distance_abs,
    )
    if not all(isfinite(x) for x in numeric) or min(numeric) < 0:
        raise ValueError("Tolerances, costs and minimum stop distances must be finite and nonnegative")
    if max_pattern_bars is not None and max_pattern_bars < 1:
        raise ValueError("max_pattern_bars must be >= 1 or None")
    if max_holding_bars is not None and max_holding_bars < 1:
        raise ValueError("max_holding_bars must be >= 1 or None")
    _validate_candles(candles)

    fee_rate = fee_bps_per_side / 10000.0
    slip_rate = slippage_bps_per_side / 10000.0
    patterns = _confirmed_patterns(candles, pivot_left, pivot_right, ratio_tolerance)

    signals: list[tuple[int, CrabPattern, float, float, float, float]] = []
    no_entry = 0
    for pattern in patterns:
        d_entry, stop, tp1, tp2 = _pattern_prz(pattern)
        xa_extension = (
            (d_entry - pattern.x.price) / pattern.xa
            if pattern.side == "SHORT"
            else (pattern.x.price - d_entry) / pattern.xa
        )
        if require_xa_1618_confluence and not _within_level(
            xa_extension, 1.618, ratio_tolerance
        ):
            continue

        first = pattern.confirmation_index + 1
        last = len(candles) - 1
        if max_pattern_bars is not None:
            last = min(last, pattern.confirmation_index + max_pattern_bars)
        signal_index = None
        for i in range(first, last + 1):
            if pattern.side == "SHORT" and float(candles[i]["high"]) >= d_entry:
                signal_index = i
                break
            if pattern.side == "LONG" and float(candles[i]["low"]) <= d_entry:
                signal_index = i
                break
        if signal_index is None:
            no_entry += 1
            continue
        signals.append((signal_index, pattern, d_entry, stop,
                        tp1 if take_profit_mode == "tp1" else tp2,
                        xa_extension))

    signals.sort(key=lambda x: (x[0], x[1].confirmation_index))
    trades: list[CrabTrade] = []
    skipped = {
        "invalid_risk": 0,
        "below_min_stop_distance": 0,
        "invalid_target": 0,
        "overlapping_position": 0,
    }
    last_exit_index = -1

    for signal_index, pattern, d_entry, stop, target, xa_extension in signals:
        entry_index = signal_index + 1
        if entry_index >= len(candles):
            continue
        if entry_index <= last_exit_index:
            skipped["overlapping_position"] += 1
            continue

        # If the 3.618 invalidation level was already touched on the PRZ
        # signal candle, do not open a trade after the stop has been breached.
        signal_bar = candles[signal_index]
        if (
            (pattern.side == "SHORT" and float(signal_bar["high"]) >= stop)
            or (pattern.side == "LONG" and float(signal_bar["low"]) <= stop)
        ):
            skipped["invalid_risk"] += 1
            continue

        entry_ref = float(candles[entry_index]["open"])
        if pattern.side == "SHORT":
            reference_risk = stop - entry_ref
            entry_fill = entry_ref * (1.0 - slip_rate)
            initial_risk = stop - entry_fill
            target_is_valid = target < entry_ref
        else:
            reference_risk = entry_ref - stop
            entry_fill = entry_ref * (1.0 + slip_rate)
            initial_risk = entry_fill - stop
            target_is_valid = target > entry_ref

        if (
            not all(isfinite(x) for x in (entry_ref, reference_risk, initial_risk))
            or entry_ref <= 0 or reference_risk <= 0 or initial_risk <= 0
        ):
            skipped["invalid_risk"] += 1
            continue
        min_required = max(
            min_stop_distance_abs,
            entry_ref * min_stop_distance_pct / 100.0,
        )
        if reference_risk < min_required:
            skipped["below_min_stop_distance"] += 1
            continue
        if not target_is_valid:
            skipped["invalid_target"] += 1
            continue

        last_index = (
            min(len(candles) - 1, entry_index + max_holding_bars - 1)
            if max_holding_bars is not None else len(candles) - 1
        )
        exit_index = last_index
        exit_ref = float(candles[last_index]["close"])
        exit_reason = "time" if max_holding_bars is not None else "end_of_data"
        stop_gap = False

        for j in range(entry_index, last_index + 1):
            bar = candles[j]
            op, hi, lo = (float(bar[k]) for k in ("open", "high", "low"))
            if pattern.side == "SHORT":
                gap_stop = j > entry_index and op >= stop
                stop_hit = hi >= stop
                target_hit = lo <= target
            else:
                gap_stop = j > entry_index and op <= stop
                stop_hit = lo <= stop
                target_hit = hi >= target

            if stop_hit:
                exit_index = j
                exit_ref = op if gap_stop else stop
                exit_reason = "stop"
                stop_gap = gap_stop
                break
            if target_hit:
                exit_index = j
                exit_ref = target
                exit_reason = f"target_{take_profit_mode}"
                break

        if pattern.side == "SHORT":
            exit_fill = exit_ref * (1.0 + slip_rate)
            gross_r = (entry_ref - exit_ref) / initial_risk
        else:
            exit_fill = exit_ref * (1.0 - slip_rate)
            gross_r = (exit_ref - entry_ref) / initial_risk

        slippage_r = (
            abs(entry_fill - entry_ref) + abs(exit_fill - exit_ref)
        ) / initial_risk
        fee_r = fee_rate * (entry_fill + exit_fill) / initial_risk
        costs_r = fee_r + slippage_r
        net_r = gross_r - costs_r

        d_xa_ratio = (
            (d_entry - pattern.x.price) / pattern.xa
            if pattern.side == "SHORT"
            else (pattern.x.price - d_entry) / pattern.xa
        )
        trades.append(CrabTrade(
            pattern.side,
            pattern.x.index, pattern.a.index, pattern.b.index, pattern.c.index,
            pattern.confirmation_index, signal_index, entry_index, exit_index,
            entry_ref, entry_fill, d_entry, stop, target, exit_ref, exit_fill,
            reference_risk, initial_risk, pattern.ratio_ab_xa,
            pattern.ratio_bc_ab, 2.24, d_xa_ratio,
            gross_r, fee_r, slippage_r, costs_r, net_r,
            exit_reason, stop_gap,
        ))
        last_exit_index = exit_index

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
        "strategy": "CRAB-A",
        "take_profit_mode": take_profit_mode,
        "pattern_count": len(patterns),
        "signal_count": len(signals),
        "trade_count": len(trades),
        "no_entry_pattern_count": no_entry,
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
            for reason in ("stop", "target_tp1", "target_tp2", "time", "end_of_data")
        },
        "trades": [asdict(t) for t in trades],
        "assumptions": {
            "pivot_method": f"strict local high/low pivots, {pivot_left} left / {pivot_right} right, available only after right-side confirmation",
            "swing_sequence": "bearish L-H-L-H; bullish H-L-H-L",
            "ratio_tolerance_relative": ratio_tolerance,
            "ab_xa_range": [0.382, 0.618],
            "bc_ab_range": [0.382, 0.886],
            "entry": "first post-C-confirmation candle touching 2.24 AB extension; next candle open fill",
            "stop": "3.618 AB extension",
            "take_profit": "TP1 0.618 retracement of CD or TP2 at A; tested as separate full-exit variants",
            "xa_1618_confluence_required": require_xa_1618_confluence,
            "minimum_stop_distance_pct": min_stop_distance_pct,
            "minimum_stop_distance_abs": min_stop_distance_abs,
            "max_pattern_bars": max_pattern_bars,
            "max_holding_bars": max_holding_bars,
            "same_bar_stop_and_target": "stop first",
            "cost_model": "adverse entry/exit fills; fees on fill notional; slippage separate; funding not included",
            "source_limitations": "pivot detection, ratio tolerance, exact entry fill, TP allocation and stop-trailing trigger are not specified by TSG",
        },
        "data_note": "Binance USD-M Futures candles are valid only for Binance instruments; not MT5 broker history or XAUUSD.",
    }
