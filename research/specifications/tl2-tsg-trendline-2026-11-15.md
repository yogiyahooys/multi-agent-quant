# TL2 source-faithful specification — TSG trendline article (2026-11-15)

Source: https://tradingstrategyguides.com/trendline-trading-strategy/
Title: How to Draw Trendlines Correctly (3 Rules)
Author: Ben Losier
Published: 2026-11-15
Fetched live: 2026-12-27

## Source facts (not assumptions)
1. An uptrend line connects higher lows and is drawn below price. A downtrend line connects lower highs and is drawn above price.
2. Start at an obvious turning point; do not force a line through a range or arbitrary candles.
3. Choose wick anchors or candle-body anchors and use the same method consistently.
4. Stops belong beyond wick extremes, even when the trendline itself is drawn through candle bodies.
5. Two points draw a line; a third touch that respects the line and closes on the correct side confirms it.
6. A touch is a zone, not an exact price. The article's example third touch was within about 0.2% of the line.
7. A close well through the line is a break, not a touch. A wick alone is not a break.
8. Steeper trendlines tend to break sooner. The article reports a scan of 30 large names/funds and about 4,000 daily trendlines; steepest third median lifetime ~10 trading days, flattest third about twice as long. This is descriptive evidence, not an entry filter threshold.
9. For an uptrend-line short:
   - wait for a candle close below a confirmed uptrend line;
   - wait for price to return to the underside;
   - the retest candle must touch the line and close back below;
   - short entry is after the retest (exact fill convention is not specified);
   - stop above the retest high / beyond wick extremes;
   - exit if price closes back above the line.
10. The source's worked example had a five-touch uptrend line before breakdown, then a retest several days later. Five touches are an example, not a required minimum.
11. Source examples are daily charts. It says the same idea may be used on other timeframes, but asks readers to test them; it does not specify an instrument restriction.

## Source ambiguities (must remain visible)
- No formal swing-high/low algorithm or pivot left/right confirmation is specified.
- The article says obvious turning points, but does not define a minimum separation or trendline slope.
- The 0.2% tolerance is an example ("about"), not a universal parameter.
- No maximum number of bars between third touch, break, and retest is stated.
- No exact market/limit entry price or fill timing is specified.
- "Above the retest high" and "beyond the wicks" do not specify a buffer.
- No fixed profit target, reward/risk target, trailing rule, or maximum holding period is stated.
- The line-reclaim exit is stated as a close back above the line, but intrabar handling and exact exit fill are not stated.
- Article's statistical scan does not define all sample construction details or provide a full downloadable dataset.

## Mechanical variant TL2-A (proposed, not source fact)
This is a coding interpretation to be tested separately; it must never be described as the exact article system.

- Direction: bearish break of a confirmed rising support line only; bullish inverse is a separate version.
- Anchor method: run two separate variants, wick anchors and body anchors; never mix them within one line. When using body anchors, use body lows/highs consistently for line touches and retests, but always place the stop beyond the retest candle's wick high.
- Swing method: strict local pivot low on the selected anchor series with 2 bars left and 2 bars right; pivot becomes usable only after the second right-side bar closes.
- Candidate line: join two confirmed higher pivot lows, ordered by time.
- Confirmation: third distinct retest after the second pivot is confirmed; candle low within ±0.20% of projected line and candle close >= line for an uptrend support.
- Break: first subsequent candle close strictly below projected line; wick penetration alone does not count.
- Retest: after break, a wick/body high enters the line zone (±0.20%, matching the selected anchor method) and closes below line. Primary baseline has no retest timeout because the source specifies none; a 48-bar timeout is a separately labelled sensitivity variant.
- Entry: next candle open, short.
- Stop: retest candle wick high plus a pre-registered adverse buffer (initial coding value 1 bp, an assumption); if reference entry is at/above stop, reject and count the signal.
- Exit: stop or first candle close above the then-current projected line, whichever occurs first. Exit at next candle open after reclaim confirmation to avoid same-close fill lookahead. A close back above before retest invalidates that break; wait for a fresh close-break.
- No fixed TP in the primary version because the source specifies none. No retest timeout or time stop is applied in the primary baseline; 48-bar retest and 240-bar holding caps are separately labelled operational variants.
- Cost model: explicit adverse fill prices, fee on entry and exit notional, spread if available, funding at actual funding timestamps. If unavailable, report each missing cost and do not call the result fully costed.
- No lookahead: all pivot anchors, third-touch confirmation, break, and retest must be known at candle close; entry only on the following open.
- Ambiguity sensitivity: test 0.10%, 0.20%, 0.30% touch zones and 24/48/96-bar retest windows only on training/validation data; choose/freeze one specification before any holdout inspection.

## Pre-registration / validation
- Use Binance USD-M Futures candles only for Binance-listed perpetual instruments.
- Store raw candle hash, symbol, interval, requested period, actual first/last candle, API source and retrieval timestamp.
- Train/validation periods must be chronological. Keep 2026 holdout sealed until rules and parameters are frozen.
- Require per-trade ledger with initial risk, stop gap, actual fills, fees, slippage, funding, gross/net P&L and R components.
- Compare TL2-A against TL1 only after both are run through the same audited engine and same candle sample.
- Report trade count, win rate, PF, expectancy, max drawdown, costs, and confidence intervals; stratify by instrument and timeframe.
- A small number of trades or confidence interval spanning zero is inconclusive, not evidence of an edge.
