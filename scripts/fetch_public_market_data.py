"""Fetch public reference XAUUSD candles and save them with BB/RSI(2) analysis."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from strategies.bb_rsi2 import evaluate_bb_rsi2_setup
from tools.indicators import calculate_bollinger, calculate_rsi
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

    closes = [row["close"] for row in candles]
    bands = calculate_bollinger(closes, 20, 2.0)
    rsi2 = calculate_rsi(closes, 2)
    strategy_setup = evaluate_bb_rsi2_setup(candles)
    result["analysis"] = {
        "bollinger_20_2": bands,
        "rsi_2": round(rsi2, 4) if rsi2 is not None else None,
        "strategy_setup": strategy_setup,
        "note": "A setup is only a research signal; public reference candles may differ from broker candles.",
    }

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
        "analysis": result["analysis"],
        "csv": str(output),
        "json": str(report_path),
        "warning": "Reference data only; not a broker feed and not guaranteed real-time.",
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
