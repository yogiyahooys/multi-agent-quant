# Trading Strategy Guides research log — 2026-12-27

## Scope and evidence
This is an incremental inventory and source extraction, not a claim that the whole TSG archive has been exhaustively classified. Live page fetches were performed on 2026-12-27. Strategy source facts are separated from mechanical choices.

## Newly verified source inventory

| Strategy family | Article | Source date | Status |
|---|---|---:|---|
| Trendline / break-retest | How to Draw Trendlines Correctly (3 Rules) | 2026-11-15 | Newer source; requires separate implementation from older TL1 |
| Fibonacci + trendline | Fibonacci Trend Line Strategy | 2021-06-29; updated Nov 2026 | Extracted; rules still need complete formalization |
| Harmonic | Gartley | 2024-05-21 | Original baseline/variants tested by Railway agent; failed |
| Harmonic | Butterfly | 2024-05-07 | Confirmation-entry experiment HAR2-E1 failed |
| Harmonic | Crab | 2018-02-14 | Next baseline queued; exact source rules extracted |
| SMC / ICT / price action | Order Block Trading Strategy: The 3-Candle Confirmation | 2026-12-03 | Detailed source has empirical 5m study; prior local implementation must not be conflated with this article |
| Price action | The Best Day Trading Price Action Strategy | approx. 2024 | General discretionary framework; needs a fully objective variant before backtest |
| SMC / ICT | What Is an ICT Order Block? (Complete Guide) | 2026 (recent) | Additional distinct OB definition; do not merge with 3-candle article |

## Exact source rules and unresolved points

### Crab harmonic — https://tradingstrategyguides.com/crab-pattern-harmonic-trading-strategy/
Source states:
- AB retraces 0.382–0.618 of XA.
- BC retraces 0.382–0.886 of AB.
- CD extends 2.24–3.618 of AB; ideal D is 1.618 of XA.
- Bearish example: sell at/after D once minimum PRZ boundary (2.24 AB extension) is reached; entry may occur anywhere from 2.24 to 3.618.
- Initial stop at 3.618 extension; article then says move stop to D completion / trail beyond successive highs once price moves favorably.
- TP1: 0.618 retracement of CD. TP2: break below A; alternatively trail.
- Symmetric rules for bullish trades.
- Harmonic indicator/platform drawing mentioned; no explicit fixed timeframe or asset restriction beyond Forex examples/platform availability.
Ambiguities to preserve:
- Article describes PRZ and multiple extension components (including alternate AB=CD 1.24 or 1.618); exact swing-pivot algorithm and allowed tolerance are not specified.
- Exact confirmation/entry fill convention is not specified; direct level entry is described.
- Stop wording mixes fixed 3.618 extension and subsequent movement to D; sequence needs careful chronological interpretation.
Mechanical assumptions for any future test must be separately versioned: confirmed pivots only, tolerance, entry after D is observable, stop-first when both stop and target touched intrabar, position sizing/R denominator, and whether partial exits are modeled.

### Butterfly harmonic — https://tradingstrategyguides.com/butterfly-harmonic-pattern-trading-strategy/
Source states:
- AB ideal 0.786 retracement of XA.
- BC 0.382–0.886 retracement of AB.
- CD 1.618–2.618 extension of AB; D 1.272–1.618 extension of XA.
- Article says tradeable on all timeframes, but authors prefer higher timeframes.
- Reversal pattern; D beyond X. Source mentions equivalent AB=CD minimum and alternate 1.27 AB=CD more common; 1.27 XA important in PRZ.
- This source has overlapping/partly inconsistent phrasing around CD extension and D XA extension; do not silently resolve.
- Entry/SL/TP and swing identification need extraction from remaining full article before implementation.

### Gartley / Bat — https://tradingstrategyguides.com/gartley-harmonic-pattern-trading-strategy/
Source states:
- Gartley B = 0.618 XA; BC 0.382–0.786 AB; D = 0.786 XA; CD 1.27–1.618 AB; another section says CD often equals AB.
- Bullish example: buy near D, with 1.272 mentioned as earliest direct level; SL below X; TP equal to XA price distance projected from D.
- Bat B = 0.382 or 0.50 XA (not beyond 0.618); D = 0.886 XA.
- General entry modes: direct Fib level, reversal-candle confirmation, or trendline momentum break.
- Reader comment says authors prefer higher timeframe, usually above M30; this is commentary, not a formal rule.
- Internal source contradiction: 0.786 XA D versus CD 1.27–1.618 AB and often AB=CD. Treat the D-XA ratio as defining, retain the CD condition as a second constraint and test sensitivity rather than silently picking one.

### Trendline drawing — https://tradingstrategyguides.com/trendline-trading-strategy/
New 2026-11-15 article states:
- A trendline joins turning points: higher lows for rising support, lower highs for falling resistance.
- Pick wicks or bodies consistently; article argues stop should be beyond wick extremes.
- Two points draw a line; third retest that respects line and closes on correct side confirms it.
- Third touch example within about 0.2% of line; treat as a narrow zone, not exact price.
- Steep lines break sooner; shallow support may remain valid.
- The break/retest is called the common trendline trade. Full exact entry/exit/stop details should be extracted before coding.
- No universal timeframe or instrument rule; examples are daily stocks/funds.
This is materially different from the older TL1 implementation (two rising pivot lows, third touch tolerance, close-break, underside retest). It deserves a separate source-faithful spec and test, not a retroactive rewrite of TL1.

### Fibonacci trendline — https://tradingstrategyguides.com/fibonacci-trend-line-strategy/
Source updated November 2026:
- Fib retracements: 23.6%, 38.2%, 50%, 61.8%, 78.6%, 88.6%.
- Primary extension targets: -0.272, -0.618, -1.618; other listed levels -0.180, -0.786, -1.000, -2.000, -2.618, -4.236.
- Best environment is trending markets; source says not useful in sideways/consolidating markets.
- Swing anchors are high/low in trend direction; higher timeframe Fib levels may be more significant.
- Still requires extraction of exact entry/stop/exit/confluence rules from full article before test.

### Order Block — 2026-12-03 article
Source: https://tradingstrategyguides.com/order-block-trading-strategy/
- Bullish OB: last red/down candle before a strong bullish displacement; bearish is inverse.
- Displacement rule: body >= 2x average body of previous 20 candles AND close above the red candle high (inverse for bearish).
- OB is last opposite-color candle among the three candles before displacement.
- Zone is full OB candle range (low to high).
- Wait for retest into zone; article explicitly says many naive OBs fail.
- Source reports a 5-minute study on 30 large US stocks/funds over 59 sessions: 9,834 OBs; 6,654 retested same day. One illustrated day had 12 OBs, 11 retests, 7 failed, 4 held.
- Remaining exact confirmation, stop, target and aggregate outcome table must be captured before backtest. The article's own sample is equities, not Binance perps or MT5.
Do not confuse this source with the older locally formalized OB variant (first retest, three-candle confirmation, fixed 2R) or with ICT OB pages.

### Price action — https://tradingstrategyguides.com/day-trading-price-action/
- Discretionary framework: support/resistance, swing highs/lows, trendlines, candle interaction/rejection; no required indicator.
- Higher-timeframe levels described as more significant.
- No complete deterministic entry/exit/SL/TP rule in the extracted source section; not backtest-ready until a specific setup is selected.

## Existing research results (from Railway automation run reports; Binance perpetual data only)
- Trendline TL1: audit fixed several implementation/data issues (gap fills, forming candle, truncated history, pivot behavior); 2020–2025 across 5 perps: 1d 8 trades / -8.4R; 4h 124 trades / PF 0.66 / -53R; 1h 725 trades / PF 0.24 / -1462R. Subsequent variants (stop buffer, fixed targets, 200-SMA filter) did not produce robust positive edge. This rejects tested TL1 specification, not all trendline methods.
- Gartley original: validation expectancy 2024–25: 1d -1.01R (3 trades), 4h -0.46R (18), 1h -0.25R (46); source CD/D ratio contradiction flagged. 2026 holdout unused.
- Bat original: validation expectancy 1d +1.85R (3), 4h +0.11R (13), 1h +0.24R (56), but training negative across all three and validation 95% intervals include zero; no robust edge.
- Bat E1 stop buffer: validation 1h +0.03R (56), 4h -0.06R (13), 1d +1.31R (3); train negative; no robust edge.
- Butterfly HAR2-E1 confirmation entry: 1h validation 20 trades, PF 0.11, approx -0.92R per trade; 4h train -0.35R (15 trades), validation +0.62R (7 trades, CI includes zero); no robust edge.
- All above are Binance perpetual results, not MT5 or XAUUSD broker data. Small samples and wide uncertainty matter.

## Current engineering / persistence blockers
- Railway research API was previously deployed as research-api; this turn's browser fetch of /health and /api/v1/status failed because the host was not accessible to the web browser. No new endpoint run or fresh backtest is claimed here.
- Railway cloud automation reports repeatedly say push to yogiyahooys/multi-agent-quant returned HTTP 403; work/commits remained on ephemeral run VM paths (/app/repo and /app/patches). This must be treated as an unresolved persistence failure, not a successful GitHub sync.
- Preserve MT5-specific code/config/secrets; never commit credentials.
- Next bounded task: HAR3 Crab original baseline with no-lookahead pivot confirmation, then validate against source ambiguities; in parallel, extract the complete 2026 trendline article and create a distinct TL2 specification. Do not load 2026 holdout until strategy selection is frozen.


## Fresh verification performed 2026-12-27
- Live /health: status=ok, service=ai-trading-research-lab. /api/v1/status: online, mode=research_only, mt5_execution_enabled=false.
- /openapi.json (v0.3.0) exposes health, status, Binance USD-M Futures klines and only one strategy backtest route: /api/v1/research/trendline-break-retest. No Crab/Butterfly/Gartley/Bat backtest endpoint is exposed; no fresh Crab backtest can honestly be claimed through this API without new code/deployment.
- Fresh BTCUSDT 1h 365-day trendline run: 8,760 bars (2025-12-27T01:00Z–2026-12-27T00:00Z), 60 trades, win rate 3.33%, PF 0.1279, net -113.3406R, expectancy -1.889R/trade, max drawdown 118.235R, costs 74.2108R. Exits: 53 stops, 5 line-reclaims, 2 time exits. Fee 5 bps/side and slippage 2 bps/side. Binance USD-M Futures only; not MT5/XAUUSD and not OOS validation.
- Previous report was -114.12R/PF 0.1219. Small discrepancy may reflect data refresh/engine state; latest endpoint snapshot is recorded, not a corrected prior result. Costs are material (74.21R, about 65% of absolute net loss).
- Audit flag: some stop outcomes are much worse than -1R after costs (examples -9.68R and -10.72R). Investigate tiny/ill-conditioned initial risk denominators and R normalization before comparing PF/expectancy across systems. API response omits per-trade risk denominator. This is an engine/spec audit flag, not proof that the source strategy itself is invalid.
- GitHub persistence succeeded through the connected GitHub contents API: initial commit 98f9225b71f1fe81e50bf53aea2fb878ad86261c created this log; this update records fresh endpoint evidence. The separate Railway cloud-agent GitHub App 403 remains unresolved for automatic hourly commits.
