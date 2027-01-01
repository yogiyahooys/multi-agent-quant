# Research run — 2027-01-01

## Verified infrastructure state
- Railway project: AI Trading Research Lab.
- Production environment: `9c130119-252f-49f5-926a-f950098d8a62`.
- Service: `research-api`.
- Railway service domain: `research-api-production-1977c2e0.up.railway.app`, target port 8080.
- Latest deployment returned by Railway on this run: SUCCESS, created 2026-12-25T18:34:42Z, branch master, commit `7697cf3698deac5efeaa301a39e24a12b83538dc`.
- No deployment newer than 2026-12-25 was listed. Therefore do not claim the Dec 30/31 trendline code/audit branch is deployed.
- HTTP reads of /health, /api/v1/status, and /openapi.json via web retrieval were inaccessible on this run. No new API backtest was executed. This is an access/verification limitation, not evidence the service is down.
- No Railway config, MT5 config, or deployment was changed.

## Source inventory and deduplication update
TSG strategy index: https://tradingstrategyguides.com/articles/
The index currently exposes 69 pages and includes categories such as ICT vs SMC, Price Action Strategies, and All Trading Strategies. Recent distinct article topics include:
- SMC Liquidity Inducement (2026-12-14): https://tradingstrategyguides.com/the-complete-guide-to-smc-liquidity-inducement-in-forex/
- SMC Inducement (2026-12-07): https://tradingstrategyguides.com/the-complete-guide-to-smc-inducement-in-forex/
- Order Block 3-Candle Confirmation (2026-12-03): https://tradingstrategyguides.com/order-block-trading-strategy-the-3-candle-confirmation-tested-on-real-charts/
- ICT Market Maker Models (2026-11-30): https://tradingstrategyguides.com/the-complete-guide-to-ict-market-maker-models-mmbm-mmsm/
- ICT FVG in E-mini S&P Futures (2026-11-23): https://tradingstrategyguides.com/complete-guide-to-ict-fair-value-gaps-in-e-mini-sp-futures/
- BOS vs CHoCH (2026-11-20): https://tradingstrategyguides.com/bos-vs-choch-is-the-trend-over-or-not/
- SMC Breaker Blocks and Mitigation (2026-11-16): https://tradingstrategyguides.com/the-complete-guide-to-smc-breaker-blocks-and-mitigation/
- ICT Turtle Soup (2026-11-09): https://tradingstrategyguides.com/the-complete-guide-to-ict-turtle-soup-setups-in-forex-trading/
- ICT Silver Bullet (2026-10-05): https://tradingstrategyguides.com/the-complete-guide-to-the-ict-silver-bullet-strategy/

Deduplication rule: retain separate articles when execution rules or instruments differ; group near-duplicate title/updated pages under one canonical strategy family, but retain all URLs and versions in source metadata. No claim that all 69 index pages have been fully parsed yet.

## Source-exact strategy specifications

### Four Candle Hammer
Canonical source: https://tradingstrategyguides.com/technical-analysis-strategy/
- Context: trend-following pullback; author recommends Daily, says intraday and swing use are possible; mentions stocks, Forex, crypto; can take long and short.
- Long rules: 20-day new high; four consecutive days of retracement against prevailing uptrend; day-5 close above day-4 close; buy at day-5 close or day-6 open; stop 10 pips below day-5 low; target 3 times entry-to-stop distance.
- Short: source says use same rules in reverse and shows a sell example; exact short rule text is not separately enumerated.
- Ambiguities: exact pullback candle definition, whether high-day includes current day, pip size per instrument, treatment of entry at close versus next open, and exact mirrored short semantics.
- No backtest result generated in this run.

### Trendline break-retest (newer TSG guide)
Canonical source: https://tradingstrategyguides.com/trendline-trading-strategy/
- Draw line from two clear swing points; third distinct touch/rejection validates.
- Choose wick or body anchors consistently. Stops should be beyond wicks.
- Break is a candle close through the line, not a wick.
- For uptrend breakdown: wait for close below confirmed line, then retest underside and close below; stop above retest high; close back above line invalidates.
- Examples shown are Daily charts; article says concept can be used on other timeframes but requires testing.
- Ambiguities: exact swing/pivot algorithm, tolerance (example approximately 0.2%, not a universal parameter), maximum retest wait, target, position sizing.
- Earlier Railway trendline backtests are not valid evidence for this newer source-exact version; prior API implementation used assumed pivots and only returned SHORT trades.

### Trendline validation article
https://tradingstrategyguides.com/trendline-trading-how-to-draw-validate-and-trade-breaks/
- Two prominent swing points establish tentative line; third distinct rejection validates.
- Must keep wick/body anchor type consistent; do not force line through significant bodies.
- Source includes QQQ options worked example and a 4-hour close invalidation in that example. This is not a universal forex stop rule.

### ICT Silver Bullet
https://tradingstrategyguides.com/the-complete-guide-to-the-ict-silver-bullet-strategy/
- Windows in New York time: 03:00–04:00, 10:00–11:00, 14:00–15:00.
- Higher-timeframe draw on liquidity from 15m/1h; execution 1m/5m.
- Sweep opposing liquidity, then displacement/MSS, then a clean 3-candle FVG.
- Entry on retrace to FVG boundary or 50% CE within active window.
- SL 1–2 pips beyond displacement swing or 1 pip beyond FVG invalidation (source alternatives).
- Target baseline 10–15 pips in major FX; for higher ATR pairs use opposing liquidity, minimum 1:2.
- Ambiguities: exact swing definition, displacement threshold, DST/time-zone handling, spread and pip convention. No test run.

### SMC Liquidity Inducement
https://tradingstrategyguides.com/the-complete-guide-to-smc-liquidity-inducement-in-forex/
- Example uses 15m POI / London session; conservative confirmation on 1m or 3m.
- Bullish example: unmitigated bullish OB/FVG/Breaker below inducement in discount; wait for IDM sweep and POI mitigation; conservative CHoCH body close then retest FVG/OB; aggressive entry on 15m sweep candle close back above inducement with rejection wick.
- SL 2–3 pips below POI/sweep low; TP1 external swing high that generated inducement; TP2 higher-timeframe external liquidity (equal highs/daily swing highs/HTF FVG).
- Article claims typical 1:4 to 1:8; this is a source claim, not verified performance.
- Ambiguities: exact IDM/swing and POI algorithms, minimum rejection wick, news filter, execution costs. No test run.

### Harmonic family
Gartley source: https://tradingstrategyguides.com/gartley-harmonic-pattern-trading-strategy/
- Gartley B 61.8% XA, D 78.6% XA; article describes stop below X for bullish pattern and target equal XA distance projected from D.
- Bat B 38.2–50% XA (not more than 61.8%), D 88.6% XA; alternative D 2.618 BC.
- Butterfly B 78.6% XA, D 1.27–1.618 extension of XA; separate Butterfly article says stop beyond 1.618 XA.
- Crab B 38.2–61.8% XA, D 1.618 extension XA; alternate D 3.14 BC.
- Article allows direct level, reversal-candle confirmation, or trendline-break entry methods. These are distinct variants and must not be blended into one test.
- Exact C ratio, swing confirmation, pattern tolerance, and exits vary by article. Do not assume all pattern variants share one stop/target.
- No new harmonic backtest in this run.

## No-lookahead and test discipline
- Do not confirm a pivot using future candles and trade as if it were known at the pivot bar; only expose pivots after their right-side confirmation bars have closed.
- For Four Candle Hammer, primary mechanical version should enter at next session open; close-of-signal-day fill is a separate idealized variant.
- For ICT/SMC, FVG/MSS/sweep must be confirmed on closed candles; order activation only after the complete FVG exists.
- Keep instrument-specific tick size, pip size, contract multiplier and session timezone explicit.
- Split development, validation and untouched holdout chronologically. Do not optimize on holdout.
- Report trade count, win rate, PF, expectancy, max drawdown on equity including open positions, gross/net PnL, fees, spread, slippage, funding where applicable, and per-instrument/timeframe stability.
- If SL and TP are both touched inside one candle, use lower-timeframe data or a conservative stop-first assumption and disclose it. Model gap-through-stop fills at the next available price, not the stop price.

## Prior trendline results (historical record, not rerun here)
Previous API outputs recorded in prior reports:
- M5 30d: 74 trades, 5.41% win, PF 0.4472, -115.6451R.
- M15 90d: 72 trades, 6.94% win, PF 0.0321, -3434.4745R.
- H1 365d: 59 trades, 1.69% win, PF 0.0908, -117.3685R.
- H4 365d: 6 trades, 0% win, PF 0, -6.9872R.
All returned SHORT trades only. M15 had extremely small stop distances and an R-cost distortion. Treat these as implementation diagnostics, not a final test of source-exact trendline rules. No max drawdown/expectancy audit is available in those summaries.

## This run's completed work and blockers
- Fresh web lookup performed 2027-01-01.
- Railway project/service/deployment/domain state inspected through connected Railway app.
- Confirmed latest deployment remains 2026-12-25 SUCCESS from master commit 7697cf3; no new deployment was made.
- Public domain identified: https://research-api-production-1977c2e0.up.railway.app
- Web retrieval of /health, /api/v1/status and /openapi.json failed as inaccessible. Thus no endpoint schema or fresh backtest could be verified this run.
- GitHub branch current head confirmed as 8b0cbde80b84ef969675105f5f70da6f2fb707ad.
- Do not overwrite existing files or MT5 configuration. Continue in research branch with new dated files only.
- Next: regain direct authenticated HTTP/API access from Andronix/phone or inspect service runtime logs via Railway; then audit the live endpoint's deployed source and implement/validate the source-exact trendline and Four Candle Hammer separately. Add LONG/SHORT symmetry tests before accepting any strategy result.
