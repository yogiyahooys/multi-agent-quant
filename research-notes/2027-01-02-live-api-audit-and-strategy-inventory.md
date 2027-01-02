# Research update — 2027-01-02

## Verified infrastructure (live this run)
- Railway project: AI Trading Research Lab; production service `research-api` online, 1/1 replica, no recent failures or pending changes.
- Live deployment: `e17ba25c-38c4-418c-87a3-c744e1e131cd`, SUCCESS, branch `master`, commit `7697cf3698deac5efeaa301a39e24a12b83538dc`, created 2026-12-25.
- Live domain: https://research-api-production-1977c2e0.up.railway.app (port 8080).
- Fresh GETs: /health returned status ok; /api/v1/status returned online, mode research_only, mt5_execution_enabled false; /openapi.json confirms only /health, /api/v1/status, /api/v1/market/klines and /api/v1/research/trendline-break-retest.
- Railway HTTP edge logs for 2027-01-01 08:00 to 2027-01-02 08:36 Asia/Makassar returned zero rows. This does not invalidate direct scrape checks above; it indicates no matching edge log rows in that window (or logs not retained/visible).

## Fresh live API backtest
Request: GET /api/v1/research/trendline-break-retest?symbol=BTCUSDT&interval=5m&days=30&fee_bps_per_side=5&slippage_bps_per_side=2
- Source: Binance USD-M Futures public API, BTCUSDT perpetual, 5m; 8,640 bars; candle range 2026-12-03 00:40 UTC to 2027-01-02 00:35 UTC.
- Trades: 73; all SHORT.
- Win rate: 5.48%; PF 0.4425; net -117.8435R; expectancy -1.6143R/trade; max closed-trade cumulative drawdown 125.1997R; costs 147.512R.
- Exit reasons: 66 stop, 3 line_reclaim, 4 time.
- Not OOS-validated. This is one rolling 30-day sample, not an independent holdout.
- Important: 147.512R costs show that tiny stop distances make fixed bps costs dominate R. Do not interpret this as normal market loss; the risk denominator is frequently too small. Reject this endpoint variant for trading.

## Code audit — actual deployed master files
Inspected on GitHub master:
- railway_api/app.py
- railway_api/research/strategies/trendline_break_retest.py
- railway_api/research/backtest.py
- railway_api/tests/test_trendline_strategy.py

Findings:
1. Deployed endpoint only calls `run_trendline_break_retest`, not generic `run_backtest`.
2. Trendline endpoint implements SHORT only. The generic helper supports LONG/SHORT but is not wired into an endpoint.
3. Trendline pivot lows are wick pivots with 2 left / 2 right bars, only used after right-side confirmation; this avoids premature pivot lookahead.
4. It uses a fixed 0.20% touch tolerance, retest deadline 48 bars, max holding 240 bars. These are code assumptions, not source-specified values.
5. Source does not specify a fixed TP; code exits on stop, line reclaim, or 240-bar time limit.
6. Stop fills at the stop price even when a bar opens through it; gap/slippage-through-stop is not modeled, so this is optimistic.
7. Costs charge (fee + slippage) on entry and exit notional; spread and funding are absent. Funding matters for perpetuals.
8. Drawdown is computed from closed-trade cumulative R, not mark-to-market equity while positions are open.
9. The generic helper also assumes stop price fill and stop-first when both SL/TP touched same bar. It is not currently used by this trendline endpoint.
10. Existing unit test only checks delayed pivot confirmation; no coverage for gaps, tiny stops, cost stress, same-bar collisions, OOS splits, or LONG.

## TSG inventory additions and source-derived rules

### Trendline — deduplicated into distinct article families
- New article: https://tradingstrategyguides.com/trendline-trading-strategy/ (2026-11-15), "How to Draw Trendlines Correctly (3 Rules)": wick OR body consistently; stop beyond wicks; two points draw, third touch confirms; touch can be within roughly 0.2%; shallow lines may outlast steep lines; uptrend break requires close below confirmed line, wait underside retest that closes below, stop above retest high, exit if close back above. Example is Daily charts. No universal numeric TP/timeframe filter supplied.
- Older Trend Breaker article: https://tradingstrategyguides.com/trend-line-trading/ (2023-12-01): MACD 12/26/9, SMA 8, EMA 20; top-down H4/H1/M15; entry after three candles confirm beyond trendline; SL beyond last support/resistance on M15; TP 1:3. This is a different system; do not deduplicate into the pure trendline break-retest method.
- Endpoint's 2-left/2-right pivots, 0.20% tolerance, 48-bar retest and 240-bar time exit are assumptions; not identical to the new TSG article's discretionary "obvious swing" and third-touch validation.

### Four Candle Hammer — source spec (not yet backtested)
URL: https://tradingstrategyguides.com/technical-analysis-strategy/ (2018-04-17).
- Market makes a 20-day new high.
- Identify four consecutive days of pullback against prevailing uptrend.
- Fifth-day close must be above fourth-day close.
- Buy at fifth-day close OR sixth-day open.
- SL 10 pips below fifth-day low.
- TP = 3 times entry-to-stop distance (1:3).
- Source says daily is recommended; intraday and swing are also mentioned; says usable for stocks, Forex and crypto; explicitly says reverse same rules for SELL.
- For causal primary test use sixth-day open. Close-of-fifth-day entry must be separate because same-close execution is an idealized alternative.
- Ambiguities: exact mechanical definition of "20-day new high" timing; "four-day pullback" does not explicitly say four red candles or four lower closes; 10-pip definition depends on instrument. No indicator filter.
- Not backtested here: Railway API has no Four Candle endpoint and only Binance candle data; pip definition for BTCUSDT is not supplied by source. Do not invent a pip size. Need instrument-specific feed/contract conventions or a separately labeled non-source assumption before test.

### Fibonacci
- New: https://tradingstrategyguides.com/fibonacci-retracement-levels/ (2026): swing high/low is defined by 5 candles on each side; uptrend anchor from lowest low after previous swing high to new swing high that breaks old high; draw only after the new high is confirmed five candles later; levels 38.2, 50, 61.8; confluence with prior resistance/support; close relative to zone is confirmation. Downtrend mirrors. This is a much more objective anchor rule than arbitrary retrospective Fib drawing.
- Existing: https://tradingstrategyguides.com/fibonacci-trend-line-strategy/ (2021, updated Nov 2026): use only trending markets; draw left-to-right; combine trendline and Fib; price must touch trendline between 38.2 and 61.8; buy/sell trigger by close across 38.2 or 50 depending on touch zone; add second entry at 50; move stops as price hits 50 and 78; exit both at 100% line. Details for exact initial stop and exact swing/zone tie-breaks need extraction before coding.
- Existing channel strategy: https://tradingstrategyguides.com/fibonacci-retracement-strategy/ (2023): Fibonacci Channel, any market/timeframe per article; trend and two consolidations define channel; entry after push and pullback to channel. Several discretionary steps and exact SL/TP still need extraction.
- Dedup rule: do not merge generic retracement ruler, Fib+trendline, and Fib-channel into one strategy.

### Harmonic patterns
- Shared source: https://tradingstrategyguides.com/gartley-harmonic-pattern-trading-strategy/ (2024-05-21):
  - Gartley B=61.8% XA; D=78.6% XA.
  - Bat B=38.2% or 50% XA (not above 61.8%); D=88.6% XA.
  - Butterfly B=78.6% XA; D=1.27–1.618 XA beyond X.
  - Crab B=38.2–61.8% XA; D=1.618 XA beyond X.
  - C may be 38.2, 50, 61.8, 78.6, or 88.6% retracement of AB.
  - Entry methods are alternatives: direct Fibonacci level, reversal candle confirmation, or trendline break after reaction. These must be separate test variants.
- Butterfly detail: https://tradingstrategyguides.com/butterfly-harmonic-pattern-trading-strategy/ (2024-05-07): AB=78.6% XA; BC=38.2–88.6% AB; CD=1.618–2.618 AB and 1.272–1.618 XA; example entry near D; SL beyond 1.618 XA; TP1=A, TP2 trailing beyond last swing. Example uses GBP/USD H4; article says patterns may be used across timeframes but prefers higher timeframes.
- Crab detail: https://tradingstrategyguides.com/crab-pattern-harmonic-trading-strategy/ (2018-02-14): AB=38.2–61.8% XA; BC=38.2–88.6% AB; CD=2.24–3.618 AB or 1.618 XA; entry at/after 2.24 PRZ; SL at 3.618 extension; TP1=0.618 retracement of CD, TP2 below A; reverse for bullish. Wide stop/high volatility noted.
- Swing point detection and tolerance, pattern completion timing, stop buffer and trailing stop are not fully mechanical in source and need explicit non-lookahead rules.

### SMC / ICT / price action / breakout
- New: https://tradingstrategyguides.com/order-block-trading-strategy/ (2026-12-03): displacement candle body >=2x average body of prior 20 candles and closes beyond opposite candle high/low; OB is last opposite candle within prior three candles; zone is full OB candle range. Retest: candle 1 taps; candle 2 must not close through zone; candle 3 closes beyond candle 1 high (bullish) or below candle 1 low (bearish); enter at candle 3 close; SL beyond zone and all three candles; TP 2R. TSG's own sample: 30 US stocks/funds, 59 sessions, 5m; 9,834 OBs, 6,654 retests, 2,883 held, 3,422 failed (counts do not sum to 6,654; source may have unclassified cases); confirmed entries 1,437, approx +1R/100 trades before fees/slippage. Treat as source-reported descriptive study, not independently reproduced result.
- New: https://tradingstrategyguides.com/the-complete-guide-to-smc-order-blocks-in-forex/ (2026): HTF H4/D1 bias; preceding liquidity sweep; displacement leaves unmitigated FVG; structural BOS/CHoCH; premium/discount alignment. Exact entry/exit still to be extracted; do not combine with 3-candle OB method.
- New: https://tradingstrategyguides.com/the-complete-guide-to-smc-liquidity-inducement-in-forex/ (2026): inducement as internal pullback liquidity before BOS; source example shows H4 bias, M15 inducement/OB and M1 CHoCH/FVG entry; example numbers are illustrations, not universal parameters.
- Breakout/pullback reference: https://tradingstrategyguides.com/trading-strategies-for-beginners/ (2026): pullback to 20-day average with close back up; breakout closes above resistance then retests as support; stop below old ceiling. Need precise target/timeframe and shorts before coding.
- Price action category: https://tradingstrategyguides.com/day-trading-price-action/ (2024): price action prioritized; indicators are secondary context, not standalone. Full mechanical setup still needs extraction.
- Harmonic patterns, Fibonacci, trendline, SMC/ICT, price action and indicator families must remain separate strategies unless source itself combines them.

## Current limitations and next steps
- Public API is live but currently exposes only trendline backtest; no generic strategy-run endpoint, no Four Candle, Fib, harmonic, SMC, or long-side trendline implementation.
- No MT5 or XAUUSD broker history connected; Binance USD-M BTCUSDT only.
- Next engineering priorities: add min stop-distance/tick validation; model stop gaps at next available open/worse fill; expose LONG/SHORT trendline; add mark-to-market drawdown; funding/spread scenarios; transaction ledger timestamps; OOS split before any tuning.
- Then implement Four Candle with explicit daily candle mechanics and instrument-specific pip/tick conventions; keep close-of-day and next-open fills as separate variants.
- Do not change live deployment or MT5 config as part of this research note. No live trades.
