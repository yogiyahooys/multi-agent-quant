"""Run the BB + RSI(2) historical backtest on an MT5-exported OHLC CSV."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from validation.bb_rsi2_backtest import run_bb_rsi2_backtest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="CSV with time,open,high,low,close columns")
    parser.add_argument("--output", default="reports/validation/bb_rsi2_backtest.json")
    parser.add_argument("--risk-per-trade", type=float, default=0.01)
    parser.add_argument("--max-holding-bars", type=int, default=96)
    parser.add_argument("--spread-price", type=float, default=0.0)
    parser.add_argument("--slippage-price", type=float, default=0.0)
    args = parser.parse_args()

    with Path(args.input).open("r", encoding="utf-8-sig", newline="") as handle:
        rates = list(csv.DictReader(handle))
    result = run_bb_rsi2_backtest(
        rates,
        risk_per_trade=args.risk_per_trade,
        max_holding_bars=args.max_holding_bars,
        spread_price=args.spread_price,
        slippage_price=args.slippage_price,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps(result["metrics"], indent=2))
    print(f"Report: {output}")


if __name__ == "__main__":
    main()
