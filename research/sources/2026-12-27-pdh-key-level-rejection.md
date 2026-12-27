# Additional TSG strategy source extraction — 2026-12-27

Both pages below were fetched live on 2026-12-27. They are new inventory entries, not backtested strategies.

## 1. Previous Day High/Low (PDH/PDL)
URL: https://tradingstrategyguides.com/previous-day-high-and-low-trading-strategy-complete-guide/
Author: Ben Losier
Published: 2026-12-24
Family: price action / liquidity sweep / breakout-retest

### Source-stated levels and context
- PDH and PDL are the absolute prior-session wick high and wick low.
- For equities, source says use RTH 9:30 AM–4:00 PM EST; for 24-hour FX/crypto/index futures, use the platform's daily rollover, typically 5:00 PM EST.
- Execution recognition timeframe: 5m, 10m, or 15m during high-volume London or New York hours.
- Sweep penetration: 3–10 ticks/points beyond PDH/PDL.
- Rejection candle: closes back inside prior day's range; examples include shooting star, long-wick pin bar, bearish engulfing.
- Volume condition: high volume with limited price progress (absorption) on the sweep candle, or expanding volume on the reversal candle.
- MSS: 1m–3m break of the latest swing low for bearish reversal / latest swing high for bullish reversal.
- The article also describes a separate breakout-continuation model: close firmly outside PDH/PDL on heavy volume and defend the level on retest.

### Risk/exit details available from source extraction
- Checklist states stop 1–2 ticks beyond sweep wick extreme.
- Checklist states minimum 1:2 measured R:R to first logical trouble area (VWAP or session midpoint).
- The article warns against moving stop to breakeven before a fresh lower swing high/higher swing low forms.
- It warns not to target full opposite extreme every trade; session equilibrium (50% midpoint) or VWAP can stall price; scale partial profits at intermediate support/resistance.
- Avoid major macro news in next 15–30 minutes.
- No consistent universal instrument list beyond equities, FX, crypto, and index futures examples; session definition varies by instrument.

### Ambiguities / contradictions
- Main setup criteria says sweep at least 3–10 ticks; checklist says stop 1–2 ticks beyond wick. These are different distances and must not be conflated.
- Article introduces both sweep reversal and breakout continuation, but they require separate specs/backtests.
- Exact volume threshold ("heavy"/"above average"), swing definition for MSS, exact target selection, partial-exit fraction and final exit are not fully deterministic in extracted text.
- Article's FAQ claims 45–60% win rate and 1:2–1:4 R:R; this is an article claim, not independently verified evidence and must not be used as a backtest prior.
- The article's claims about institutional stop clusters are explanatory assertions, not directly observable variables in OHLCV data.

## 2. Key Level Rejection
URL: https://tradingstrategyguides.com/key-level-rejection-strategy-the-complete-trading-guide/
Author: Ben Losier
Published: 2026-12-22
Family: price action / liquidity sweep / support-resistance rejection

### Source-stated setup
- Key level sourced from higher timeframe Daily, 4H, or 1H.
- Level must have at least two prior clean touchpoints/rejections on the higher timeframe.
- Price must sweep beyond level by several ticks, beyond recent swing highs/lows.
- Rejection candle wick must be at least 65% of total high-low range (the body description also says wick 2–3x body).
- Candle closes entirely back on the original side of the level.
- Volume: above-average spike during wick formation is a confirmation; article says volume confirmation separates valid rejections from slow drifts.
- Body direction is secondary, but a close in the reversal direction is described as stronger confirmation.

### Source-stated execution and risk
- Do not enter before rejection candle closes.
- Bearish: sell-stop one tick below rejection candle low, or market entry at following candle open.
- Bullish: buy-stop one tick above rejection candle high.
- Stop beyond rejection wick plus 0.5–1.0 ATR buffer; explicit bearish formula: wick high + (1.0 × ATR).
- Target next major opposing higher-timeframe structural level (opposing swing high/low) or dynamic 20-period EMA on daily chart.
- Skip if projected R:R is below 2:1; source says typical baseline is 2:1 to 3.5:1.
- Risk sizing: reduce position size rather than moving stop closer if risk exceeds portfolio limit (article mentions typically 1–2%).
- Confluences listed: anchored VWAP / 200 EMA, volume climax, PDH/PDL, RSI divergence, unmitigated FVG.

### Timeframes / caveats
- Higher timeframe for level: Daily, 4H, or 1H.
- Execution examples: 5m or 15m; FAQ calls 1H and 4H optimal balance, and gives 15m execution using 4H levels as a favorite active-day-trading approach. These are not a single fixed timeframe rule.
- Article says the method can be used in stocks, forex, futures, and crypto.
- It is discretionary how to define "major" level, "two clean touches", "several ticks", above-average volume, and opposing structural target.
- A second checklist gives 65% wick ratio and 2:1 target requirement. ATR stop buffer range is 0.5–1.0 ATR, with 1.0 ATR formula example. Preserve this as a parameter sensitivity range, not a single source-mandated constant.

## Backtest readiness
- Key Level Rejection is more fully specified than general price-action material but still requires explicit mechanical choices for HTF level discovery, swing confirmation, tick/ATR units, volume baseline, order type, partial exits and target selection.
- PDH/PDL requires instrument-specific session calendars and rollover definitions; one generic 24-hour daily candle cannot be applied to all asset classes.
- Both must be separate strategy specs and must not be mixed with the existing trendline or order-block implementations.
- No performance claim is made here; neither has been backtested.
