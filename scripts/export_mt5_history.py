"""Export historical MT5 candles to CSV for offline strategy backtesting."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timedelta, timezone
from pathlib import Path

from tools import mt5_connection, mt5_tools
from tools.config_loader import load_yaml

TIMEFRAME_MINUTES = {
    "M1": 1, "M5": 5, "M15": 15, "M30": 30,
    "H1": 60, "H4": 240, "D1": 1440, "W1": 10080,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", required=True, help="Exact broker symbol, e.g. XAUUSDm")
    parser.add_argument("--timeframe", default="M15", choices=sorted(TIMEFRAME_MINUTES))
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    if args.days < 1:
        parser.error("--days must be at least 1")

    root = Path(__file__).resolve().parents[1]
    mt5_cfg = load_yaml(root / "config" / "tool_config.yaml").get("mt5", {})
    terminal_path = mt5_cfg.get("terminal_path")
    if not terminal_path:
        raise RuntimeError("Set mt5.terminal_path in config/tool_config.yaml first")

    count = int(args.days * 1440 / TIMEFRAME_MINUTES[args.timeframe]) + 10
    now = datetime.now(timezone.utc)
    mt5_connection.initialize(
        terminal_path=terminal_path,
        timeout_seconds=mt5_cfg.get("initialize_timeout_seconds", 30),
    )
    try:
        rates = mt5_tools.get_rates_from(
            args.symbol,
            args.timeframe,
            now,
            count=count,
        )
    finally:
        mt5_connection.shutdown()

    rates = sorted(rates, key=lambda row: int(row["time"]))
    output = Path(args.output) if args.output else root / "data" / "history" / f"{args.symbol}_{args.timeframe}_{args.days}d.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["time", "open", "high", "low", "close", "tick_volume"])
        writer.writeheader()
        for row in rates:
            writer.writerow({
                "time": datetime.fromtimestamp(int(row["time"]), tz=timezone.utc).isoformat().replace("+00:00", "Z"),
                "open": row["open"],
                "high": row["high"],
                "low": row["low"],
                "close": row["close"],
                "tick_volume": row.get("tick_volume", ""),
            })
    print(f"Exported {len(rates)} candles: {output}")


if __name__ == "__main__":
    main()
