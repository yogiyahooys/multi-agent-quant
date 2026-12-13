"""Fetch public reference XAUUSD candles and save them as CSV/JSON."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from data.public_market_data import fetch_yahoo_chart


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbol", default="XAUUSD=X", help="Yahoo symbol; default is XAUUSD=X (spot reference)")
    parser.add_argument("--interval", default="15m", choices=["1m", "2m", "5m", "15m", "30m", "60m", "90m", "1h", "1d"])
    parser.add_argument("--range", dest="range_", default="5d", choices=["1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "ytd", "max"])
    parser.add_argument("--output", default=None, help="CSV output path")
    parser.add_argument("--include-incomplete", action="store_true", help="Keep the currently forming candle")
    args = parser.parse_args()

    result = fetch_yahoo_chart(args.symbol, args.interval, args.range_, include_incomplete=args.include_incomplete)
    candles = result["candles"]
    if not candles:
        raise SystemExit("No completed candles returned. Check the symbol, interval, or market session.")

    root = Path(__file__).resolve().parents[1]
    output = Path(args.output) if args.output else root / "data" / "public" / f"{args.symbol.replace('=', '_')}_{args.interval}.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    fields = ["time", "open", "high", "low", "close", "tick_volume"]
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(candles)

    report_path = output.with_suffix(".json")
    report_path.write_text(json.dumps({**result, "candles": candles}, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps({
        "source": result["source"],
        "symbol_requested": result["symbol_requested"],
        "symbol_returned": result["symbol_returned"],
        "interval": result["interval"],
        "completed_candles": len(candles),
        "latest_candle": candles[-1],
        "csv": str(output),
        "json": str(report_path),
        "warning": "Reference data only; not a broker feed and not guaranteed real-time.",
    }, indent=2))


if __name__ == "__main__":
    main()
