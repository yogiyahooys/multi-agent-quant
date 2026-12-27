from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from research.strategies.trendline_break_retest import run_trendline_break_retest
from research.strategies.tl2_break_retest import run_tl2_break_retest
from research.strategies.crab_harmonic import run_crab_harmonic

DATA_FILE = Path(
    "research/datasets/"
    "binance_usdm_btcusdt_1h_2023-01-01T0000Z_to_2025-12-26T2300Z.csv"
)
START_MS = 1_672_531_200_000  # 2023-01-01T00:00:00Z
TRAIN_END_MS = 1_735_686_000_000  # 2024-12-31T23:00:00Z
VALIDATION_START_MS = 1_735_689_600_000  # 2025-01-01T00:00:00Z
END_MS = 1_766_790_000_000  # 2025-12-26T23:00:00Z
INTERVAL_MS = 3_600_000
EXPECTED_TOTAL = 26_184
EXPECTED_TRAIN = 17_544
EXPECTED_VALIDATION = 8_640
FEE_BPS = 5.0
SLIPPAGE_BPS = 2.0


def utc(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat()


def load_data(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    source_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    required = {
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "quote_asset_volume", "number_of_trades",
        "taker_buy_base_volume", "taker_buy_quote_volume", "ignore",
    }
    candles = []
    with path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if set(reader.fieldnames or []) != required:
            raise RuntimeError(f"Unexpected Binance dataset columns: {reader.fieldnames}")
        for i, row in enumerate(reader):
            try:
                candle = {
                    "time": int(row["open_time"]),
                    "open": float(row["open"]),
                    "high": float(row["high"]),
                    "low": float(row["low"]),
                    "close": float(row["close"]),
                    "volume": float(row["volume"]),
                    "close_time": int(row["close_time"]),
                }
            except (TypeError, ValueError, KeyError) as exc:
                raise RuntimeError(f"Malformed row {i}") from exc
            candles.append(candle)

    if len(candles) != EXPECTED_TOTAL:
        raise RuntimeError(f"Expected {EXPECTED_TOTAL} bars, received {len(candles)}")
    if candles[0]["time"] != START_MS or candles[-1]["time"] != END_MS:
        raise RuntimeError("Dataset start/end do not match the frozen pre-2026 period")
    for i, c in enumerate(candles):
        o, h, l, cl = (c[k] for k in ("open", "high", "low", "close"))
        if not all(math.isfinite(v) and v > 0 for v in (o, h, l, cl)):
            raise RuntimeError(f"Invalid OHLC at row {i}")
        if l > min(o, cl) or h < max(o, cl) or l > h:
            raise RuntimeError(f"Inconsistent OHLC at row {i}")
        if i and c["time"] - candles[i-1]["time"] != INTERVAL_MS:
            raise RuntimeError(f"Hourly gap/duplicate at row {i}")

    train = [c for c in candles if c["time"] <= TRAIN_END_MS]
    validation = [c for c in candles if c["time"] >= VALIDATION_START_MS]
    if len(train) != EXPECTED_TRAIN or len(validation) != EXPECTED_VALIDATION:
        raise RuntimeError(
            f"Unexpected chronological split: train={len(train)}, validation={len(validation)}"
        )
    manifest = {
        "provider": "Binance USD-M Futures public market data via connected Binance source",
        "symbol": "BTCUSDT",
        "contract_type": "PERPETUAL",
        "interval": "1h",
        "dataset_file": str(path),
        "dataset_sha256": source_hash,
        "total_bars": len(candles),
        "first_candle_open_utc": utc(candles[0]["time"]),
        "last_candle_open_utc": utc(candles[-1]["time"]),
        "train_period_utc": [utc(START_MS), utc(TRAIN_END_MS)],
        "train_bars": len(train),
        "validation_period_utc": [utc(VALIDATION_START_MS), utc(END_MS)],
        "validation_bars": len(validation),
        "interval_continuity": "verified: every adjacent open time differs by 3600000 ms",
        "costs": {"fee_bps_per_side": FEE_BPS, "slippage_bps_per_side": SLIPPAGE_BPS},
        "limitations": [
            "Funding is excluded; perpetual-futures results are not fully costed.",
            "Historical spread and order-book liquidity impact are not modelled separately.",
            "No 2026 candles are loaded or evaluated by this workflow.",
            "2025-01-01 through 2025-12-26 is validation; the final five days of 2025 are excluded to avoid overlap with the prior TL1 audit sample. No parameter tuning is performed here.",
            "This is Binance BTCUSDT USD-M data, not MT5 broker history and not XAUUSD.",
        ],
    }
    return candles, manifest


def bootstrap_ci(trades: list[dict[str, Any]], seed: int = 20261227) -> dict[str, Any]:
    values = [float(t["net_r"]) for t in trades]
    n = len(values)
    if n < 20:
        return {
            "expectancy_r_95pct_block_bootstrap": None,
            "win_rate_95pct_wilson": None,
            "note": "Fewer than 20 trades; interval estimate is withheld as too unstable.",
        }

    rng = random.Random(seed)
    block = min(5, n)
    reps = 2000
    means = []
    for _ in range(reps):
        sample: list[float] = []
        while len(sample) < n:
            start = rng.randrange(n)
            sample.extend(values[(start + j) % n] for j in range(block))
        sample = sample[:n]
        means.append(sum(sample) / n)
    means.sort()
    lo = means[int(0.025 * reps)]
    hi = means[int(0.975 * reps)]

    wins = sum(v > 0 for v in values)
    p = wins / n
    z = 1.96
    denom = 1 + z*z/n
    center = (p + z*z/(2*n)) / denom
    half = z * math.sqrt((p*(1-p) + z*z/(4*n))/n) / denom
    return {
        "expectancy_r_95pct_block_bootstrap": [round(lo, 5), round(hi, 5)],
        "win_rate_95pct_wilson": [round(max(0.0, center-half), 5), round(min(1.0, center+half), 5)],
        "bootstrap": {"method": "circular moving-block bootstrap", "block_length_trades": block, "replications": reps, "seed": seed},
        "note": "Intervals are descriptive; overlapping trades/serial dependence and small samples limit inference.",
    }


def write_trades(path: Path, trades: list[dict[str, Any]]) -> None:
    if not trades:
        path.write_text("no_trades\n", encoding="utf-8")
        return
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(trades[0].keys()), lineterminator="\n")
        writer.writeheader()
        writer.writerows(trades)


def reconcile(strategy: str, trades: list[dict[str, Any]]) -> float:
    diffs = []
    for t in trades:
        if t["side"] == "SHORT":
            fill_pnl_r = (float(t["entry_fill_price"]) - float(t["exit_fill_price"])) / float(t["initial_risk"])
        else:
            fill_pnl_r = (float(t["exit_fill_price"]) - float(t["entry_fill_price"])) / float(t["initial_risk"])
        diffs.append(abs(float(t["net_r"]) - (fill_pnl_r - float(t["fee_r"]))))
    maximum = max(diffs, default=0.0)
    if maximum > 1e-8:
        raise RuntimeError(f"{strategy} ledger does not reconcile: max diff={maximum}")
    return maximum


def run_one(name: str, period: str, candles: list[dict[str, Any]], output: Path, fn) -> dict[str, Any]:
    result = fn(candles)
    trades = result.pop("trades", [])
    result["ledger_reconciliation_max_abs_r"] = reconcile(name, trades)
    result["confidence_intervals"] = bootstrap_ci(trades)
    write_trades(output / f"trades_{name}_{period}.csv", trades)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="pre2026-validation-output")
    args = parser.parse_args()
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    all_candles, manifest = load_data(DATA_FILE)
    train = [c for c in all_candles if c["time"] <= TRAIN_END_MS]
    validation = [c for c in all_candles if c["time"] >= VALIDATION_START_MS]

    results: dict[str, Any] = {"manifest": manifest, "periods": {}}
    for period, candles in (("train_2023_2024", train), ("validation_2025", validation)):
        period_results: dict[str, Any] = {}
        period_results["TL1_wick_legacy_logic"] = run_one(
            "tl1", period, candles, out,
            lambda data: run_trendline_break_retest(
                data, fee_bps_per_side=FEE_BPS, slippage_bps_per_side=SLIPPAGE_BPS
            ),
        )
        for anchor in ("wick", "body"):
            period_results[f"TL2_A_{anchor}"] = run_one(
                f"tl2_{anchor}", period, candles, out,
                lambda data, anchor=anchor: run_tl2_break_retest(
                    data, anchor_mode=anchor, fee_bps_per_side=FEE_BPS,
                    slippage_bps_per_side=SLIPPAGE_BPS,
                    touch_tolerance_pct=0.20, stop_buffer_bps=1.0,
                    pivot_left=2, pivot_right=2,
                    max_retest_bars=None, max_holding_bars=None,
                ),
            )
        for tp in ("tp1", "tp2"):
            period_results[f"CRAB_A_{tp}"] = run_one(
                f"crab_{tp}", period, candles, out,
                lambda data, tp=tp: run_crab_harmonic(
                    data, take_profit_mode=tp, pivot_left=2, pivot_right=2,
                    ratio_tolerance=0.03, require_xa_1618_confluence=False,
                    fee_bps_per_side=FEE_BPS, slippage_bps_per_side=SLIPPAGE_BPS,
                    max_pattern_bars=None, max_holding_bars=None,
                ),
            )
        results["periods"][period] = period_results

    results["protocol"] = {
        "strategy_parameters_frozen": True,
        "parameter_search": "none",
        "train_validation_order": "chronological; train 2023-2024, validation 2025",
        "holdout_2026": "not accessed",
        "funding_included": False,
        "spread_liquidity_modelled": False,
        "interpretation": "No strategy is selected from these results; validation metrics are reported, not optimized.",
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (out / "metrics.json").write_text(
        json.dumps(results, indent=2, allow_nan=False), encoding="utf-8"
    )
    print(json.dumps({
        "dataset_sha256": manifest["dataset_sha256"],
        "train_bars": manifest["train_bars"],
        "validation_bars": manifest["validation_bars"],
        "results": {
            period: {
                name: {
                    "trade_count": metrics.get("trade_count"),
                    "win_rate_pct": metrics.get("win_rate_pct"),
                    "profit_factor": metrics.get("profit_factor"),
                    "net_r": metrics.get("net_r"),
                    "expectancy_r": metrics.get("expectancy_r"),
                    "max_drawdown_r": metrics.get("max_drawdown_r"),
                    "costs_r": metrics.get("costs_r"),
                    "ledger_reconciliation_max_abs_r": metrics.get("ledger_reconciliation_max_abs_r"),
                }
                for name, metrics in entries.items()
            }
            for period, entries in results["periods"].items()
        },
        "holdout_2026_accessed": False,
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
