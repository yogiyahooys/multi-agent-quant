# Backtest Engine Audit — 2026-12-29

## Scope inspected
Read-only inspection of /home/yogiyahooys/ai-trading/backtest_ema.py, candle_test.py, ema_pullback.py and multi_scan.py. No files were modified and no backtest was launched.

## Findings in backtest_ema.py
- Data source is Binance USD-M Futures REST endpoint https://fapi.binance.com/fapi/v1/klines, interval 5m. This is not Octa/MT5 and does not represent XAUUSD broker data.
- Pulls 30 days of data for top 25 USDT perpetuals by current 24h quote volume. Universe selection is current, which introduces survivorship/selection bias for historical conclusions.
- Uses EMA20/EMA50 and ATR14. Entry signal is evaluated at bar i; entry is next bar open, which is preferable to same-close fill. Stop is 1.5 ATR, target 2R relative to stop, time exit at up to 48 bars.
- Fee constant FEE=0.0005 is charged as FEE*(entry+exit)/risk in R. This is a rough price-notional approximation, not a complete exchange fee schedule or contract quantity model. No slippage, spread, funding, market impact or maker/taker distinction.
- If both SL and TP are touched in one candle, code gives SL priority. This is conservative but needs explicit reporting and sensitivity checks.
- Trades are serialized by setting i=exit_i+1; no overlapping positions. This changes exposure and may hide simultaneous signals.
- No equity curve, max drawdown, trade timestamps, per-symbol ledger, MAE/MFE, confidence intervals, or per-symbol/timeframe robustness report.
- No explicit warmup validation beyond i=60; EMA and ATR initialization may influence early values.
- No explicit check for duplicate/missing candles or continuity. API paging advances by 5 minutes from last open timestamp.
- Aggregated report calculates win rate and profit factor from net R but does not report expectancy, drawdown or distribution.
- 30-day window is not a valid train/validation/OOS design and is too short to establish durable edge.

## Findings in ema_pullback.py / multi_scan.py
- Scanner uses closed candles by dropping the last kline, but scanner signals are not backtest evidence.
- Scanner and backtest use different entry contexts and data windows; don't equate signal count with tested performance.
- multi_scan.py's ema() returns only the final EMA value and uses closes; RSI/BB output is descriptive scanning, not a fully specified entry/exit strategy.
- EMA pullback code writes to ema_signals.csv; it is not a full execution simulator.

## Required fixes before trusting any new results
1. Add deterministic data snapshots and data-integrity checks; record exchange, symbol, contract type, timeframe, UTC range, download time and checksum.
2. Use historical point-in-time universe membership or fixed predeclared symbols to avoid current-volume selection bias.
3. Model quantity/contract value and fees in quote currency correctly; add spread, slippage, funding and sensitivity bands.
4. Define intrabar collision policy; keep pessimistic SL-first as baseline and report ambiguous bars separately.
5. Build per-trade ledger with entry/exit timestamps, prices, side, size, gross/net PnL, fee, slippage, funding, R, exit reason and source candle IDs.
6. Add equity curve and max drawdown (including open-position mark-to-market), expectancy, PF, win rate, median R, trade count, exposure and uncertainty intervals.
7. Test LONG and SHORT independently and combined; separate per-symbol/timeframe metrics.
8. Use chronological train/validation/OOS splits; freeze parameters before holdout. Do not use 2026 holdout for tuning.
9. Reproduce old trendline TL1/TL2-A only after recovering their exact definitions, parameters, data range and trade ledger. Existing bad aggregate results alone cannot diagnose whether the cause was pivots, fills, direction, costs or implementation.
10. Keep original local project untouched until a reviewed patch is prepared. The inspected local directory was not a Git repository.

## Execution status
No new performance metrics generated in this audit. Existing historic figures must remain labelled as prior notes, not results of this run.
