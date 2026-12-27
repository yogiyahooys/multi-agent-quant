# Trendline backtest source-code audit — 2026-12-27

## Scope
Read-only inspection of the current GitHub source on branch `master`. No production code, Railway deployment, MT5 file, or trading configuration was changed. This is a static code audit; tests were not executed in the repository runtime during this pass.

Files inspected:
- `railway_api/research/backtest.py`
- `railway_api/research/strategies/trendline_break_retest.py`
- `railway_api/app.py`
- `railway_api/tests/test_backtest.py`
- `railway_api/tests/test_trendline_strategy.py`

## Confirmed implementation facts

### Generic backtest engine
- Signals are evaluated at candle close and entry is at the next candle open.
- Stops and targets are checked using OHLC high/low.
- If stop and target are both touched in one bar, stop wins.
- Costs are calculated as `(fee_bps + slippage_bps) / 10000 * (entry + exit) / stop_distance`.
- R is normalized by the supplied `stop_distance`.
- No position size, funding, maker/taker distinction, spread series, or fill-price slippage is represented.
- Stop/target exits are filled at the exact stop/target price even if the candle opened beyond that price. This can understate gap losses.
- The generic engine has no explicit validation of OHLC consistency, timestamp ordering, duplicate bars, or finite values in every candle field.

### Trendline strategy
- Uses wick pivot lows, confirmed after `pivot_right` bars; default is 2 left / 2 right.
- Two rising confirmed pivot lows create the candidate rising support line.
- Candidate starts with `touch_count = 2`; a third in-tolerance touch confirms it.
- A close below the line marks a break; it then waits for an underside retest.
- Entry is next candle open after a retest candle closes below the line.
- Stop is the retest candle high; risk is `stop - entry`.
- A trade is skipped only if risk <= 0. There is no minimum risk in ticks, percent, ATR, or basis points.
- Exit is a stop, close back above the line, or time cap.
- No fixed TP is specified in the implementation; this is consistent with its explicit source assumption, but source article details still need a separate full extraction.
- The API exposes fee and slippage parameters but no minimum-stop-risk, funding, spread, or execution model options.

## Priority findings

### P0 — stop gap-through is not modelled
Both engines assign `exit_price = stop` when high/low crosses the stop. If a later candle opens beyond the stop, the fill should not be assumed to occur at the stop price. For a short stop, if `open > stop`, a conservative OHLC model should fill at open (plus adverse slippage); for a long stop, if `open < stop`, fill at open (minus adverse slippage). If stop is crossed intrabar after open, fill at stop plus adverse slippage. This change can materially increase losses.

### P0 — stop distance can be ill-conditioned
Trendline risk is `retest_high - next_open`. A very small positive difference is accepted. Since gross R and costs R divide by this distance, a tiny denominator can create very large negative R values. This is a plausible mechanism for the reported -9.68R / -10.72R stop trades, but must be confirmed from the trade ledger. Do not silently discard these trades: add configurable, pre-registered minimum stop distance filters (e.g. tick floor and percentage/ATR floor) as separate variants, and report how many signals they exclude.

### P0 — slippage is not represented as an execution fill
The current formula approximates two-sided slippage as a notional cost. It is not a price-level fill simulation and does not account for gap-through-stop execution. Replace with explicit adverse entry and exit fill prices, or label current method as a simplified cost approximation. Avoid double-charging if using both adjusted fills and a separate slippage deduction.

### P1 — missing funding and market microstructure
Binance USD-M perpetual trades may incur funding depending on holding time and funding timestamps. No funding is included. Spread and liquidity are also not modelled. Results must be labelled fee+slippage-only, not fully costed, until those inputs are included or shown immaterial.

### P1 — candle/data validation
Add validation for:
- all OHLC values finite and positive;
- low <= min(open, close) <= max(open, close) <= high;
- timestamps strictly increasing and unique;
- no unexpected missing intervals (or explicit gap policy);
- symbol/interval metadata and source identity retained with every run.

### P1 — R and ledger reconciliation
The trendline trade object does not store initial risk distance or gross R separately. Store at least:
- signal index, entry index, exit index;
- entry/exit reference prices and actual simulated fill prices;
- initial stop, risk distance, risk percent, tick size;
- gross P&L, fees, spread, slippage, funding, net P&L;
- gross R, each cost component in R, net R;
- exit reason and stop-gap flag.
Then independently recalculate every R from quote-currency P&L divided by initial quote-currency risk. Fail a test if the ledger does not reconcile.

## Required tests before another trendline result is trusted
1. Short stop gap: next candle opens above stop; fill must be at open plus adverse slippage.
2. Long stop gap: next candle opens below stop; fill must be at open minus adverse slippage.
3. Intrabar stop touch without gap: fill at stop plus adverse slippage.
4. Stop/target both touched: conservative stop-first policy remains deterministic.
5. Tiny stop distance: signal is flagged or excluded only under an explicit, logged threshold variant; never silently normalized.
6. Zero, negative, NaN, and infinite risk: rejected and counted in diagnostics.
7. R reconciliation: manually calculated P&L, fees, slippage and R equal ledger values.
8. Funding: test a position held across one funding timestamp, long and short with signed funding.
9. Data validation: malformed OHLC, duplicate timestamps and missing bars are detected.
10. No-lookahead pivot: a pivot cannot influence the line before its right-side confirmation bars close.

## No-lookahead assessment
The current pivot helper returns both pivot index and confirmation index; the strategy inserts pivots only at the confirmation index. This is a sound basic pattern for avoiding pivot lookahead. It still needs a regression test that alters future candles before confirmation and proves earlier signals do not change. Also verify that any future TL2 implementation never backdates a third-touch confirmation or line break.

## Current status
- Static code inspection: complete for the five files listed.
- Root cause of oversized negative R: **not proven**; tiny stop denominator is a strong candidate to test, gap fills and simplified slippage are additional concerns.
- Test execution: not run in the project runtime.
- New strategy backtests: intentionally not run until the P0 engine findings are resolved.
- Railway service: latest deployment reported SUCCESS in Railway metadata, but direct public HTTP fetch is inaccessible from the current web fetch tool. No new endpoint response or new performance run is claimed.
- Binance data remains Binance USD-M Futures proxy data, not MT5 broker history or XAUUSD.

## Next engineering action
Implement the P0 execution model and ledger fields on an isolated branch, add the required regression tests, run the test suite and compare old/new results on the exact same immutable candle dataset. Keep the original implementation and TL1 baseline intact for reproducibility. Only then create TL2 and Crab baselines.
