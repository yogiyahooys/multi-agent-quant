# Research checkpoint — 2026-12-31

## Work completed on this run

### 1. Live Railway and device re-check
- Android/Andronix Desktop Commander device `localhost` is online.
- Railway project: `AI Trading Research Lab`; production service: `research-api`.
- Service is live, latest deployment `e17ba25c-38c4-418c-87a3-c744e1e131cd`, SUCCESS, source repo `yogiyahooys/multi-agent-quant`.
- Live calls from Andronix:
  - `GET /health` -> HTTP 200.
  - `GET /api/v1/status` -> online, `research_only`, `mt5_execution_enabled=false`.
  - `GET /openapi.json` -> HTTP 200.
- No service configuration, deployment, local project, or MT5 configuration was changed.
- OpenAPI confirms the research endpoint accepts symbol, interval, days (1–365), fee_bps_per_side (0–100), slippage_bps_per_side (0–100).

### 2. Fresh API backtests actually executed
Endpoint: `/api/v1/research/trendline-break-retest`
Instrument/data: BTCUSDT, Binance USD-M Futures public API. This is not Octa/MT5 feed and not XAUUSD.
Costs: 5 bps fee + 2 bps slippage per side.
All trades returned are SHORT; no LONG side is implemented. Responses label themselves `research_only_not_oos_validated`.

| TF | Window | Bars | Trades | Win% | PF | Net R | Expectancy R | Max DD R | Costs R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 5m | 30d | 8,640 | 74 | 5.41 | 0.4472 | -115.6451 | -1.5628 | 115.6451 | 144.3136 |
| 15m | 90d | 8,640 | 72 | 6.94 | 0.0321 | -3434.4745 | -47.7010 | 3463.2144 | 3484.3141 |
| 1h | 365d | 8,760 | 59 | 1.69 | 0.0908 | -117.3685 | -1.9893 | 117.3685 | 72.9463 |
| 4h | 365d | 2,190 | 6 | 0.00 | 0.0000 | -6.9872 | -1.1645 | 6.9872 | 0.9872 |

Exit counts:
- 5m: 67 stop, 3 line-reclaim, 4 time.
- 15m: 65 stop, 2 line-reclaim, 5 time.
- 1h: 53 stop, 5 line-reclaim, 1 time.
- 4h: 6 stop.

Fresh candle ranges:
- 5m: 2026-12-01 00:55 UTC to 2026-12-31 00:50 UTC.
- 15m: 2026-10-02 01:00 UTC to 2026-12-31 00:45 UTC.
- 1h: 2025-12-31 01:00 UTC to 2026-12-31 00:00 UTC.
- 4h: 2025-12-31 04:00 UTC to 2026-12-31 00:00 UTC.

### 3. Source rules and formalization status

#### A. TSG Trendline Trading Strategy (source article)
URL: https://tradingstrategyguides.com/trendline-trading-strategy/
Source-derived rules from the article:
- Start from obvious turning points; uptrend line connects higher lows, downtrend line lower highs.
- Choose wick or body anchors and apply consistently.
- Stops should be beyond wicks.
- For an uptrend-line break/retest SHORT: wait for a candle close below a confirmed line; wait for price to return to underside; retest candle touches line and closes back below; stop above retest high; invalidate if price closes back above line.
- Source does not prescribe numerical pivot left/right, touch tolerance, retest timeout, holding cap, fixed TP, or timeframe in the retrieved passage.
Implementation assumptions in Railway endpoint (not source facts):
- wick pivots 2 bars left + 2 bars right, confirmed only after right bars;
- 0.20% touch tolerance;
- retest within 48 bars;
- stop at retest high;
- exit on stop, line reclaim, or 240-bar safety timeout; no fixed TP.
Thus endpoint is only one mechanically defined bearish variant, not all TSG trendline methods.

#### B. TSG Four Candle Hammer (source article)
URL: https://tradingstrategyguides.com/technical-analysis-strategy/
Source-derived LONG rules:
1. Make a new 20-day high.
2. Then have four consecutive days of pullback against the uptrend.
3. Fifth-day close must be above fourth-day close.
4. Buy at fifth-day close or sixth-day open.
5. Stop 10 pips below fifth-day low.
6. Target = 3 times entry-to-stop distance (1:3 R:R).
- Article says Daily is recommended for larger profits; strategy may be intraday or swing, and may be used in Forex, stocks and crypto.
- Article says reverse the same rules for SELL.
Mechanical/no-lookahead implementation decision:
- Because the fifth-day close signal is not known before that close, model fill at sixth-day open (not retrospectively at fifth-day close).
- Short mirror needs explicit reversed definitions for new 20-day low, four-day upward pullback, fifth close below fourth close, stop 10 pips above fifth-day high, target 3R. This is the article's “reverse” instruction formalized; pip size must be instrument-specific.
- Still unresolved: whether 20-day high includes the pullback day, precise definition of a “pullback day” (lower close vs lower high/low), whether gap at next open is accepted, and Forex pip conversion for non-JPY/JPY pairs. Do not code until these are declared as test assumptions.

#### C. Harmonic patterns
URL: https://tradingstrategyguides.com/gartley-harmonic-pattern-trading-strategy/
- Gartley: AB retraces 61.8% XA; BC retraces 38.2–78.6% AB; CD target 1.27–1.618 extension AB or ideal D at 78.6% XA.
- Bat: B at 38.2–50% XA (not more than 61.8%); D at 88.6% XA; source also lists 2.618 BC target.
- Butterfly: B at 78.6% XA; D beyond X, 1.27–1.618 XA (dedicated Butterfly page gives additional AB/CD ranges; keep article-specific rule sets separate).
- Crab: B at 38.2–61.8% XA; D at 1.618 XA beyond X (other target option 3.14 BC).
- Source says C can stop at common retracement levels of AB (38.2, 50, 61.8, 78.6, 88.6); this flexibility is not a single fixed entry.
- Entry confirmation, stop buffer, exact exit management, pivot confirmation algorithm and timeframe are not fully fixed by these ratios. No new harmonic backtest run on this date.

### 4. Critical source-code audit of deployed trendline endpoint
Inspected `railway_api/research/strategies/trendline_break_retest.py`, `railway_api/research/backtest.py`, `railway_api/app.py`, and `railway_api/tests/test_trendline_strategy.py` from the deployed `master` branch.

Findings:
- Pivot confirmation itself is delayed by the configured right bars; no future pivot is exposed before confirmation.
- Entry is next candle open after the retest close.
- Stop is checked before other exits; if high crosses stop, fill is assumed exactly at stop.
- **Gap risk is understated:** when a candle opens beyond the stop, the code still fills at the stop price, rather than the worse opening price. This should be fixed or explicitly tested before relying on results.
- Cost calculation is `(fee + slippage)/10000 * (entry + exit) / stop_distance`, which is the notional-cost-to-risk conversion for a unit position. This is dimensionally coherent, but costs become enormous when the stop distance is extremely small.
- Fresh 15m ledger stop-distance fraction (relative to entry) ranges from 0.000121% to 2.5446%, median 0.1449%. The smallest stop is economically unrealistic relative to the 14 bps round-trip modeled cost (7 bps per side); this denominator pathology explains why the 15m costs/negative R explode. It is not evidence of a 3,400R market move.
- Fresh 5m stop-distance range: 0.00651%–0.88176%, median 0.11025%.
- Fresh 1h: 0.01440%–2.06159%, median 0.24609%.
- Fresh 4h: 0.30492%–2.34814%, median 1.22603%.
- Max drawdown is computed from closed-trade cumulative R only; not mark-to-market equity, and no funding or spread is modeled.
- Ledger has entry/exit candle indices and prices but not timestamps; timestamps can be recovered only if the exact historical candle array is preserved alongside it. Current endpoint does not persist candle snapshots or a reproducible run ID.
- API backtest has no chronological train/validation/OOS split; none of these runs qualifies as OOS.
- The generic backtest module uses next-open entries and stop-first when both stop and target are touched on one candle, but also assumes stop-price fill without modeling gap-through execution.

### 5. Research decision
- Reject the tested endpoint variant for practical use: all four fresh timeframes have negative net R after stated costs.
- Treat the 15m aggregate magnitude as invalid for comparative performance ranking due to extremely small stop denominators and high cost/R amplification.
- Do not infer all trendline approaches fail. The endpoint tests only a bearish confirmed rising-line breakdown/retest.
- No strategy has passed out-of-sample or multi-instrument validation.
- No live trades placed. MT5 Octa remains unconnected.

## Next work
1. Add a gap-through-stop execution rule and unit tests; do not alter live deployment without a reviewed branch and verification.
2. Add minimum stop-distance/market tick constraints as explicit instrument-specific assumptions, not arbitrary optimized filters.
3. Persist candle timestamps, raw candle hash/run ID, and per-trade ledger for reproducibility.
4. Build chronological in-sample/validation/OOS splits and report OOS only after the rules are frozen.
5. Implement a separate long-side mirror for the trendline method and TSG's distinct indicator-based Trend Breaker (MACD 12/26/9, SMA 8, EMA 20, H4/H1/M15, three M15 closes beyond line, SL beyond latest S/R, TP 1:3).
6. Formalize Four Candle Hammer with declared pullback-day and 20-day-window conventions; then test both LONG and SHORT.
7. Continue deduplicated source inventory for Fibonacci channel, price action, indicators, SMC/ICT, and dedicated Bat/Butterfly/Crab pages.
