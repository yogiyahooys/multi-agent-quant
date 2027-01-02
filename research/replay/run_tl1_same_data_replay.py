from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from research.strategies.legacy_trendline_break_retest import (
    run_trendline_break_retest as run_legacy,
)
from research.strategies.trendline_break_retest import (
    run_trendline_break_retest as run_remediated,
)

SYMBOL = "BTCUSDT"
INTERVAL = "1h"
INTERVAL_MS = 3_600_000
START_MS = 1_766_797_200_000  # 2025-12-27T01:00:00Z
END_MS = 1_798_333_199_999    # 2026-12-27T00:59:59.999Z
EXPECTED_BARS = 8_760
FEE_BPS_PER_SIDE = 5.0
SLIPPAGE_BPS_PER_SIDE = 2.0
DEFAULT_DATA_FILE = (
    "research/datasets/"
    "binance_usdm_btcusdt_1h_2025-12-27T0100Z_to_2026-12-27T0000Z.csv"
)


def utc(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat()


def load_candles(path: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    raw_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
    candles: list[dict[str, Any]] = []
    with path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        required = {
            "open_time", "open", "high", "low", "close", "volume",
            "close_time", "quote_asset_volume", "number_of_trades",
            "taker_buy_base_volume", "taker_buy_quote_volume", "ignore",
        }
        if set(reader.fieldnames or []) != required:
            raise RuntimeError(f"Unexpected raw Binance CSV columns: {reader.fieldnames}")
        for index, row in enumerate(reader):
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
                raise RuntimeError(f"Malformed dataset row {index}") from exc
            candles.append(candle)

    if len(candles) != EXPECTED_BARS:
        raise RuntimeError(
            f"Expected exactly {EXPECTED_BARS} hourly bars, received {len(candles)}"
        )
    if candles[0]["time"] != START_MS or candles[-1]["time"] != END_MS - (INTERVAL_MS - 1):
        raise RuntimeError(
            f"Unexpected candle boundaries: {utc(candles[0]['time'])} .. "
            f"{utc(candles[-1]['time'])}"
        )
    for i, candle in enumerate(candles):
        o, h, l, c = (candle[k] for k in ("open", "high", "low", "close"))
        if not all(math.isfinite(v) and v > 0 for v in (o, h, l, c)):
            raise RuntimeError(f"Invalid OHLC at row {i}")
        if l > min(o, c) or h < max(o, c) or l > h:
            raise RuntimeError(f"Inconsistent OHLC at row {i}")
        if i and candle["time"] - candles[i - 1]["time"] != INTERVAL_MS:
            raise RuntimeError(f"Missing/duplicate hourly candle at row {i}")

    meta = {
        "provider": "Binance USD-M Futures public market data via connected Binance source",
        "dataset_file": str(path),
        "source_csv_sha256": raw_sha256,
        "symbol": SYMBOL,
        "contract_type": "PERPETUAL",
        "interval": INTERVAL,
        "requested_start_utc": utc(START_MS),
        "requested_end_inclusive_utc": utc(END_MS),
        "first_candle_open_utc": utc(candles[0]["time"]),
        "last_candle_open_utc": utc(candles[-1]["time"]),
        "last_candle_close_utc": utc(candles[-1]["close_time"]),
        "bar_count": len(candles),
        "interval_continuity": "verified: 3600000 ms between every adjacent open time",
        "instrument_scope": "Binance BTCUSDT USD-M perpetual only; not MT5 and not XAUUSD",
    }
    return candles, meta


def write_candles(path: Path, candles: list[dict[str, Any]]) -> str:
    columns = ["time", "open", "high", "low", "close", "volume", "close_time"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(candles)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_trades(path: Path, trades: list[dict[str, Any]]) -> None:
    if not trades:
        path.write_text("no_trades\n", encoding="utf-8")
        return
    columns = list(trades[0].keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(trades)


def inferred_legacy_stop_gaps(trades: list[dict[str, Any]], candles: list[dict[str, Any]]) -> int:
    count = 0
    for trade in trades:
        if trade.get("exit_reason") != "stop":
            continue
        bar = candles[int(trade["exit_index"])]
        if float(bar["open"]) > float(trade["stop_price"]):
            count += 1
    return count


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-file", default=DEFAULT_DATA_FILE)
    parser.add_argument("--output-dir", default="replay-output")
    args = parser.parse_args()
    data_path = Path(args.data_file)
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    candles, manifest = load_candles(data_path)
    manifest["normalized_csv_sha256"] = write_candles(out / "candles.csv", candles)
    manifest["engine_snapshot"] = (
        "legacy module copied from master baseline; remediated engine from PR branch"
    )
    manifest["strategy_parameters"] = {
        "touch_tolerance_pct": 0.20,
        "max_retest_bars": 48,
        "max_holding_bars": 240,
        "pivot_left": 2,
        "pivot_right": 2,
        "fee_bps_per_side": FEE_BPS_PER_SIDE,
        "slippage_bps_per_side": SLIPPAGE_BPS_PER_SIDE,
        "min_stop_distance_pct": 0.0,
        "min_stop_distance_abs": 0.0,
    }
    manifest["cost_limitations"] = [
        "Funding is excluded; not fully costed for perpetual futures.",
        "Historical spread and order-book liquidity impact are not modelled separately.",
        "This replay is an engine-reconciliation audit only. The 2026 sample was previously inspected and is not a clean holdout; no parameter tuning or strategy selection may use it.",
    ]

    legacy = run_legacy(
        candles,
        fee_bps_per_side=FEE_BPS_PER_SIDE,
        slippage_bps_per_side=SLIPPAGE_BPS_PER_SIDE,
    )
    remediated = run_remediated(
        candles,
        fee_bps_per_side=FEE_BPS_PER_SIDE,
        slippage_bps_per_side=SLIPPAGE_BPS_PER_SIDE,
    )

    legacy_trades = legacy.pop("trades")
    new_trades = remediated.pop("trades")
    legacy_entries = {int(t["entry_index"]) for t in legacy_trades}
    new_entries = {int(t["entry_index"]) for t in new_trades}
    comparison = {
        "legacy_trade_count": len(legacy_trades),
        "remediated_trade_count": len(new_trades),
        "shared_entry_indices": len(legacy_entries & new_entries),
        "legacy_only_entry_indices": sorted(legacy_entries - new_entries),
        "remediated_only_entry_indices": sorted(new_entries - legacy_entries),
        "legacy_inferred_stop_gap_count": inferred_legacy_stop_gaps(legacy_trades, candles),
        "remediated_stop_gap_count": remediated["stop_gap_count"],
        "legacy_net_r": legacy["net_r"],
        "remediated_net_r": remediated["net_r"],
        "legacy_profit_factor": legacy["profit_factor"],
        "remediated_profit_factor": remediated["profit_factor"],
        "legacy_expectancy_r": legacy["expectancy_r"],
        "remediated_expectancy_r": remediated["expectancy_r"],
        "note": "Trade-count/entry differences are diagnostics, not evidence of an improved strategy edge.",
    }

    summary = {
        "manifest": manifest,
        "legacy_engine": legacy,
        "remediated_engine": remediated,
        "comparison": comparison,
        "validation": "same immutable candle file used for both engines; no strategy parameter optimization",
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (out / "metrics.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False), encoding="utf-8"
    )
    write_trades(out / "trades_legacy.csv", legacy_trades)
    write_trades(out / "trades_remediated.csv", new_trades)

    print(json.dumps({
        "bars": manifest["bar_count"],
        "first": manifest["first_candle_open_utc"],
        "last": manifest["last_candle_open_utc"],
        "source_sha256": manifest["source_csv_sha256"],
        "normalized_sha256": manifest["normalized_csv_sha256"],
        "legacy": {k: legacy[k] for k in (
            "trade_count", "win_rate_pct", "profit_factor", "net_r",
            "expectancy_r", "max_drawdown_r", "costs_r"
        )},
        "remediated": {k: remediated[k] for k in (
            "trade_count", "win_rate_pct", "profit_factor", "net_r",
            "expectancy_r", "max_drawdown_r", "costs_r", "stop_gap_count"
        )},
        "comparison": comparison,
        "funding_included": False,
        "clean_oos_holdout": False,
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
