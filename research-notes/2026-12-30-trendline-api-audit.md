# Research checkpoint — 2026-12-30

## Work actually completed

### 1) Current infrastructure re-check
- Android/Andronix Desktop Commander device `localhost` is online.
- Local project remains at `/home/yogiyahooys/ai-trading`; the original project was not modified.
- Railway project: `AI Trading Research Lab`; service `research-api`; production deployment status `SUCCESS` (deployment created 2026-12-25T18:34:42Z, branch `master`).
- Live API checks from the user's Andronix device succeeded:
  - `GET /health` -> HTTP 200, `{"status":"ok","service":"ai-trading-research-lab"}`
  - `GET /api/v1/status` -> HTTP 200, `status=online`, `mode=research_only`, `mt5_execution_enabled=false`
  - `GET /openapi.json` -> HTTP 200.
- OpenAPI exposes `GET /api/v1/market/klines` and `GET /api/v1/research/trendline-break-retest`.
- Railway deployment is from `master`, not the research branch. No deployment or service configuration was changed.

### 2) Trendline API backtest actually executed
Endpoint: `/api/v1/research/trendline-break-retest`
Source: Binance USD-M Futures public API. It is NOT MT5/Octa broker data and NOT XAUUSD.
Cost inputs: 5 bps fee per side + 2 bps slippage per side.
API reports its own method assumptions:
- confirmed uptrend line; close below; wait for underside retest that closes below; stop above retest high; exit if price closes back above line;
- wick pivots with 2 bars left and 2 bars right; pivot used only after confirmation;
- touch tolerance 0.2%;
- max retest wait 48 bars; max holding 240 bars;
- no fixed profit target specified; exits are stop, line reclaim, or safety time limit.
These are implementation assumptions, not all verbatim rules from TSG. This run tests only the SHORT side (bearish break of an uptrend line). It does not test the long mirror.

#### Results returned by the live API
| Symbol | TF | Window | Trades | Win rate | PF | Net R | Expectancy R/trade | Max DD R | Cost R |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| BTCUSDT | 1h | 365d | 59 | 1.69% | 0.0908 | -117.3685 | -1.9893 | 117.3685 | 72.9463 |
| BTCUSDT | 5m | 30d | 75 | 5.33% | 0.4481 | -115.2319 | -1.5364 | 115.2319 | 142.9004 |
| BTCUSDT | 15m | 90d | 74 | 8.11% | 0.0350 | -3426.6000 | -46.3054 | 3467.2652 | 3486.3566 |
| BTCUSDT | 4h | 365d | 6 | 0.00% | 0.0000 | -6.9872 | -1.1645 | 6.9872 | 0.9872 |

All four API responses label themselves `research_only_not_oos_validated`. Each returned trade was SHORT; no LONG trades were returned.
- 1h: 53 stop exits, 5 line-reclaim exits, 1 time exit.
- 5m: 68 stop exits, 3 line-reclaim exits, 4 time exits.
- 15m: 66 stop exits, 2 line-reclaim exits, 6 time exits.
- 4h: 6 stop exits.
- The 15m result has extreme negative R and costs; do not treat the magnitude as a reliable cross-timeframe comparison until risk-unit calculation, stop distance, sizing and fee normalization are independently audited.
- The 5m/1h/4h runs are all negative after the endpoint's cost model. This rejects this exact endpoint implementation/sample, not all trendline variants.

### 3) Trendline source distinctions
Do not conflate the following TSG articles:
- Trendline Trading Strategy: https://tradingstrategyguides.com/trendline-trading-strategy/
  - Draw from obvious swing turning points; use either wick or body anchors consistently; source says stops should be beyond wicks.
- Trendline Trading: How To Draw, Validate, And Trade Breaks: https://tradingstrategyguides.com/trendline-trading-how-to-draw-validate-and-trade-breaks/
  - Two prominent swing points form a tentative line; third distinct rejection validates it; decisive close outside the line; breakout or retest entry.
- Trend Breaker Strategy: https://tradingstrategyguides.com/trend-line-trading/
  - Distinct indicator-based system: MACD 12/26/9, SMA 8, EMA 20; 4h/1h/15m top-down; after indicator confirmation and three 15m closes beyond trendline, enter; SL beyond last support/resistance; TP 1:3.
- The current API endpoint's 2-left/2-right wick pivots, 0.2% touch tolerance and max-wait/holding windows are mechanical assumptions, not exact TSG specifications. Its no-fixed-TP/line-reclaim exit also differs from Trend Breaker's 1:3 target.

### 4) Expanded source inventory (deduplicate by canonical URL, not by topic)
Additional TSG sources found:
- SMC overview: https://tradingstrategyguides.com/smart-money-concepts-smc-explained-a-complete-guide/ (2026-08-14): liquidity sweeps, MSS/structural breaks, FVG/imbalance and order-block retests. Concept guide, not yet a complete mechanical system.
- SMC entry models: https://tradingstrategyguides.com/the-ultimate-guide-to-smc-entry-models-trading-like-the-smart-money/ (2026-03-20): distinguishes risk entry at a key level from confirmation entry after price action. Not a complete fixed test rule by itself.
- ICT beginner guide: https://tradingstrategyguides.com/ict-concepts-for-beginners-the-complete-guide/ (2026-08-25): liquidity pools, FVGs, order blocks and structural shifts; needs exact mechanical definitions before backtest.
- SMC stop/target lesson: https://tradingstrategyguides.com/lecture-14-stop-loss-and-take-profit-in-smart-money-concepts-smc-logical-placement-based-on-liquidity-structure/ (2025-03-21): SL/TP based on liquidity and structure; not fixed numerical parameters in the search excerpt.
- Fibonacci Retracement: https://tradingstrategyguides.com/fibonacci-retracement-strategy/ (2023-11-08): two entries, including second at 50% Fibonacci channel; close both at 100% channel line; trailing stop mentioned. Need full source extraction and exact channel construction before coding.
- Fibonacci Trend Line: https://tradingstrategyguides.com/fibonacci-trend-line-strategy/: separate article and rule set; Fibonacci can be entry/exit/filter and trendline is used for trend/pattern context.
- Indicator combinations: https://tradingstrategyguides.com/indicator-combinations-in-forex-trading/: Strike for trend/pullback entry + ATR exit; Fibonacci + trendline for trend/pattern context. Indicator internals and parameters still require extraction.
- Big Three: https://tradingstrategyguides.com/big-three-trading-strategy/: 20/40/80 SMA; source says any timeframe and markets including stocks, futures and Forex. Full signal/exit extraction still required.
- ATR guide: https://tradingstrategyguides.com/average-true-range-atr-forex-trading/: indicator reference, not standalone entry strategy.
- Price action / inside day: https://tradingstrategyguides.com/bitcoin-price-action-strategy/: source frames the strategy for Bitcoin and discusses inside days; full exact rules still need extraction.
- SMC sweep candle: https://tradingstrategyguides.com/the-1-candlestick-for-catching-institutional-stop-hunts-the-sweep-candle-explained/: sweep-candle concept; exact rules still need extraction.
- Existing inventory continues to cover Four Candle Hammer, Gartley/Bat/Butterfly/Crab, Crab dedicated article, and Day Trading Price Action. Keep separate canonical entries for articles that discuss overlapping patterns.

## Audit conclusion
- The API is reachable and a live backtest endpoint was executed successfully.
- The exact endpoint implementation tested is decisively negative on BTCUSDT across the four tested timeframe/windows after its stated fees/slippage.
- Do not generalize this to all trendline approaches. The API implementation is a one-sided bearish break/retest variant and does not yet test a symmetric long setup or TSG's separate Trend Breaker indicator strategy.
- Before further use, inspect the API source code and validate R denominator, stop-distance handling, fee/slippage conversion, data alignment, and equity/drawdown calculations—especially the anomalous 15m output.
- The current API response does not provide trade timestamps or a clear chronological OOS split; these runs are not OOS evidence.
- No live orders were placed. MT5/Octa remains unconnected. No MT5 settings or local project files were changed.

## Next actions
1. Inspect the API's exact source implementation and reproduce a small sample of returned trades from raw Binance candles.
2. Fix/validate risk units and costs before interpreting the extreme 15m figures.
3. Obtain a per-trade timestamp ledger and chronological train/validation/OOS evaluation.
4. Implement a separate long-side mirror only as a labelled mechanical assumption, then test it independently; do not silently call it source-faithful.
5. Formalize TSG's exact Trend Breaker indicator system separately from the 3-touch trendline/retest method.
6. Continue source extraction for SMC/ICT, Fibonacci channel, harmonic exits and price-action rules before coding.
