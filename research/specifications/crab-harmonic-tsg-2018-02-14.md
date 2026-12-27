# Crab harmonic strategy — source extraction and no-lookahead specification

## Primary source
- URL: https://tradingstrategyguides.com/crab-pattern-harmonic-trading-strategy/
- Title: Best Crab Pattern Harmonic Trading Strategy – Easy 4 Step Strategy
- Author: Casey Stubbs
- Published: 2018-02-14
- Live source retrieval: 2026-12-27
- Family: harmonic / Fibonacci / reversal
- Source categories: Forex Strategies, Chart Pattern Strategies, Price Action Strategies
- The article mentions harmonic pattern indicators on TradingView and MT4, but does not prescribe one specific instrument or timeframe.

## Source-stated pattern rules (facts)
A valid Crab is described as a four-leg reversal pattern built from five swing points X-A-B-C-D. The article's text also inconsistently says "4 points or 4 swings"; its diagrams and X-A-B-C-D labels imply five pivot points.

Required Fibonacci relationships:
1. AB retraces 0.382–0.618 of XA.
2. BC retraces 0.382–0.886 of AB.
3. CD extends 2.24–3.618 of AB, or has an ideal 1.618 XA extension.
4. The article additionally describes the alternate AB=CD component in the bullish PRZ as 1.24 or 1.618 AB=CD, most often 1.618. This is an additional PRZ confluence, not clearly stated as a mandatory condition for every Crab.
5. The article describes the PRZ as an extreme/volatile area and recommends trading near D.

## Source-stated execution and risk
- Bearish example: sell when D reaches the PRZ; the minimum PRZ level is 2.24 AB extension. It says entry may be taken anywhere between 2.24 and 3.618, or as soon as 2.24 is reached. It also suggests using price action for better timing but does not define the candle trigger.
- Initial bearish stop: at the 3.618 AB extension. Once price moves in favor, move stop to D completion. The article later describes trailing above successive new highs.
- TP1: 0.618 retracement of CD.
- TP2: break/below A. Alternative: trail stop above each successive new high.
- Bullish case: use the same rules inverted.
- It warns the pattern is volatile and has a wide stop.

## Ambiguities / contradictions to preserve
- The article calls the Crab "also known as the 5-0 pattern", although these are distinct harmonic pattern names in common harmonic-pattern nomenclature. Do not encode this as a standard equivalence.
- The article says "4 points" in one drawing instruction but uses X-A-B-C-D (five pivots).
- "CD = 2.24–3.618 AB or ideal 1.618 XA" is not fully reconciled with the separate 1.24/1.618 alternate AB=CD component.
- It does not state whether all PRZ confluences must coincide, nor any maximum PRZ width.
- It does not specify a swing/pivot detection algorithm, pivot confirmation delay, tolerance around Fibonacci ratios, minimum leg size, or maximum bars between pivots.
- It does not define an objective entry confirmation candle; the primary instruction allows entry at the first 2.24 extension touch.
- It does not state an exact stop buffer, whether a wick through the 3.618 level counts as stop, or the precise trigger for moving the stop to D.
- It does not specify TP1/TP2 allocation, whether TP2 is a limit or structural close, or final position exit if TP2 is not reached.
- No explicit timeframe is prescribed. Forex is the article's principal market category; indicators on TradingView/MT4 are mentioned.
- The claimed reliability/profitability is not accompanied by a reproducible trade sample or statistical evidence.

## Mechanical variant CRAB-A (proposal; not a source fact)
This is a reproducible baseline candidate, not a claim that the article specifies every detail.

### Pivot and pattern detection
- Use confirmed fractal pivots with configurable left/right bars (initial research value 2/2); pivot becomes available only after all right-side candles close.
- Enumerate alternating X-A-B-C-D pivots in chronological order; require direction alternation and non-zero leg lengths.
- Diagram-consistent bearish geometry: X swing low → A swing high → B swing low → C swing high → D swing high (D extends above X into the sell PRZ). Bullish geometry is the inverse: X swing high → A swing low → B swing high → C swing low → D swing low (D extends below X into the buy PRZ). The article's prose does not spell out pivot polarity, so this is recorded as a diagram/standard-harmonic interpretation, not a separately stated text rule. The earlier draft had the bearish/bullish pivot polarity reversed; do not use that earlier orientation.
- Calculate AB/XA, BC/AB, CD/AB and D/XA ratios from confirmed pivot prices. For a bearish pattern, use positive leg lengths: XA=A-X, AB=A-B, BC=C-B, CD=D-C, and D/XA=(D-X)/(A-X); use absolute mirrored lengths for bullish. Define ratio tolerance as a separate parameter (initial 3% relative tolerance is a research assumption, not source guidance).
- Require AB/XA in [0.382, 0.618], BC/AB in [0.382, 0.886], CD/AB in [2.24, 3.618]. Test D/XA and alternate AB=CD only as separately labelled confluence variants; do not silently require both.

### Entry, risk and exits
- Baseline entry: first post-C-confirmation candle that reaches the 2.24 AB extension; enter at the next candle open. The 2.24 boundary is used as the mechanical D-entry reference for TP1, rather than retrospectively using the signal candle's ultimate extreme. A candle-confirmed rejection entry is a separate variant.
- Initial stop reference: 3.618 AB extension on the invalidation side. If the signal candle has already breached 3.618 before entry, or the next-open reference entry is at/beyond the stop, count and reject the signal. The stop must also produce positive actual risk after adverse entry slippage.
- TP1 reference: 0.618 retracement of CD measured from the 2.24 D-entry boundary. TP2: price reaching point A. Partial allocation is not stated by the source; the code runs TP1-only and TP2-only full-exit variants separately.
- The source's stop-to-D/trailing instruction is discretionary. Baseline CRAB-A does not move the stop; CRAB-A-Trail is a separate variant with a deterministic trigger to be specified before testing.
- If stop and target are both touched in one OHLC bar, use stop-first. Stops that gap through are filled at the adverse opening price plus adverse slippage. Charge fees on fill notional; the current baseline excludes funding and separately modelled spread/liquidity impact.

### No-lookahead and data requirements
- No pivot may be used before its right-side confirmation bars have closed.
- The D point is not known before a candle reaches the PRZ; no retrospective entry at the exact D pivot is allowed.
- Entry is on the next executable bar after the PRZ-touch signal, never at the same candle's close unless the model explicitly uses a conservative close auction assumption.
- Store the exact pivot confirmation times, ratios, PRZ boundaries, signal time, entry/exit references, simulated fills, initial risk, fees, slippage, funding, gross/net R and rejection reasons.
- Binance USD-M Futures candles may be used only for Binance-listed instruments. They are not MT5 broker data or XAUUSD history.
- Keep train/validation chronological; seal 2026 holdout until all parameters are frozen.

## Status
- Source extraction: complete for this article.
- CRAB-A code: implemented in the open research PR branch; not merged or deployed. Unit tests cover bearish/bullish geometry, right-side confirmation, PRZ timing, TP1/TP2, stop-first, stop gaps, reference-risk validation and pre-entry stop invalidation.
- Mechanical implementation details: strict 2/2 confirmed local pivots; outside bars that are both a unique high and low are excluded; same-direction consecutive pivots are replaced only by a more extreme confirmed pivot. AB/XA and BC/AB ranges use 3% relative tolerance. No pattern-age or holding-time cap is applied by default. Overlapping trades are skipped. XA 1.618 confluence is optional and off by default; alternate AB=CD confluence and stop-to-D trailing are not implemented in this baseline.
- Backtest: pre-2026 train/validation completed on Binance BTCUSDT 1h. Training 2023–2024: TP1 148 trades / -19.3153R / PF 0.7492; TP2 139 trades / -30.2223R / PF 0.6582. Validation 2025-01-01 through 2025-12-26: TP1 69 trades / -1.0880R / PF 0.9715 / expectancy CI [-0.32106, 0.36480]; TP2 68 trades / +2.5283R / PF 1.0596 / expectancy CI [-0.34632, 0.53604]. TP2's small positive validation point estimate is not supported by training or its CI; no edge is established. 2026 was not accessed. Detailed report: https://github.com/yogiyahooys/multi-agent-quant/blob/research/audit-backtest-engine-20261227/research/audits/2026-12-27-tl2-crab-pre2026-validation.md.
- Geometry correction: bearish X-low/A-high/B-low/C-high/D-high and bullish inverse are now recorded; the source article's text does not explicitly name pivot polarity, so this remains a diagram-consistent interpretation.
- Next gate: validate the frozen CRAB-A TP1/TP2 variants on chronological pre-2026 train/validation data; keep 2026 untouched.
