# Trading Strategy Research — 2026-12-29

## Run status
This is a source-inventory and infrastructure-verification checkpoint. No new backtest was executed in this run; do not treat this note as a new performance result.

## Infrastructure verified
- GitHub repository: yogiyahooys/multi-agent-quant
- Existing research branch: research/audit-backtest-engine-20261227
- GitHub permission: push=true
- Railway project: AI Trading Research Lab
- Service: research-api, production; live; latest deployment SUCCESS (2026-12-25T18:34:42Z); domain research-api-production-1977c2e0.up.railway.app; port 8080.
- Railway service has no staged changes and no variables listed by describe-service.
- Local Andronix device is online. /home/yogiyahooys/ai-trading contains backtest_ema.py, candle_test.py, ema_pullback.py, fix_rsi.py, multi_scan.py, scanner.py, ema_signals.csv and venv. This directory is not a Git working tree. Existing worker.py/app.py process state was not confirmed by the read-only command.
- Public web tool could not open Railway /health, /api/v1/status, or /openapi.json in this run. Thus endpoint contracts and API execution were not verified here.

## TSG source inventory (deduplicated by canonical article URL)
### Price action / pullback / trend following
1. Four Candle Hammer Strategy — https://tradingstrategyguides.com/technical-analysis-strategy/
   - Published 2018-04-17.
   - Source says usable for long and short, intraday and swing; recommends Daily for larger profits.
   - Buy-side rules visible in source: a 20-day new high; then four consecutive days of pullback against trend; fifth-day close above fourth-day close; buy at fifth-day close (or sixth-day open); SL 10 pips below fifth-day low; TP 3x entry-to-stop distance (1:3).
   - Source section is explicitly buy rules. Short-side mirror rules must be verified from the rest of the article before implementation; do not silently assume symmetry.
   - No specific instrument restriction; source describes stocks, Forex and cryptocurrency generally.
   - Ambiguity to resolve: execution price wording (close vs next open), pip definition for non-FX instruments, and whether the 20-day high is measured including or excluding the current day. Use only completed bars; no same-close fill unless a close-auction execution model is justified.

### Trendline / breakout
2. Trendline Trading Strategy — https://tradingstrategyguides.com/trendline-trading-strategy/
   - Recent source search result: connect obvious swing turning points; use a consistent wick or body method; put stops beyond wicks.
   - This is drawing guidance, not yet a complete mechanically testable entry/exit system.
3. Trend Breaker Strategy — https://tradingstrategyguides.com/trend-line-trading/
   - Published 2023-12-01.
   - Source excerpt specifies SMA crossing below EMA, MACD cross, price break above/below trendline, then wait for three 15-minute candles to close before entry; SL beyond last support/resistance; TP 1:3.
   - Directional indicator definitions, MA periods, MACD settings, trendline pivot construction and exact fill timing must be extracted before coding.
4. Trendline validation / breaks — https://tradingstrategyguides.com/trendline-trading-how-to-draw-validate-and-trade-breaks/
   - Recent source result: two prominent swing points, third distinct rejection validates; consistent wick/body anchors; decisive candle close outside line; breakout or retest entry.
   - Separate article from the 2023 Trend Breaker; do not merge rules.

### Fibonacci
5. Fibonacci Retracement Strategy — https://tradingstrategyguides.com/fibonacci-retracement-strategy/
   - Published 2023-11-08; Fibonacci channel strategy for trending markets, not channel breakouts.
   - Source search result outlines trend, countertrend consolidation, second ceiling/consolidation, draw Fibonacci channel, then wait for push/pullback entry.
   - Exact levels and exits require full-page extraction before implementation.
6. Fibonacci Trend Line Strategy — https://tradingstrategyguides.com/fibonacci-trend-line-strategy/
   - Distinct source article; trend filter and Fibonacci channel construction; don't deduplicate with item 5 because their rule sets differ.

### Harmonic patterns
7. Gartley Harmonic Pattern — https://tradingstrategyguides.com/gartley-harmonic-pattern-trading-strategy/
   - Published 2024-05-21.
   - Source: Gartley AB retraces 61.8% XA; BC 38.2%-78.6% AB; CD target 1.27-1.618 AB or ideal D at 78.6% XA. Buy at D for bullish pattern; sell mirror for bearish. Stop below X for bullish / above X for bearish; target distance described as XA swing distance projected from D. Full exit text still needs extraction.
   - Bat: B at 38.2% or 50% XA (not above 61.8%); D at 88.6% XA.
   - Butterfly: B at 78.6% XA; D at 1.27-1.618 extension beyond X.
   - Crab: B at 38.2%-61.8% XA; D at 1.618 extension beyond X.
   - Exact pivot confirmation and tolerance rules are not fully specified; must be mechanically fixed and logged separately.
8. Crab Pattern — https://tradingstrategyguides.com/crab-pattern-harmonic-trading-strategy/
   - Published 2018-02-14.
   - AB 0.382-0.618 XA; BC 0.382-0.886 AB; CD 2.24-3.618 extension AB or ideal 1.618 XA.
   - Bearish example: sell at D/PRZ; initial SL at 3.618 extension; TP1 0.618 retracement of CD; TP2 below A. Source discusses moving SL as trade progresses; exact trigger/timing needs specification.
   - Do not merge Crab definitions from this dedicated article with the later Gartley article without preserving variant/version.

### Indicator combinations / price action
9. Indicator Combinations in Forex Trading — https://tradingstrategyguides.com/indicator-combinations-in-forex-trading/
   - Includes Strike + ATR and Fibonacci + trendline combinations; indicator parameters need full extraction.
10. Day Trading Price Action — https://tradingstrategyguides.com/day-trading-price-action/
   - Price-action levels and candle reactions; not yet a fully mechanical strategy.

## Prior backtest evidence (historical notes; not rerun in this checkpoint)
- Previous trendline variants on BTCUSDT 1h Binance USD-M data were severely negative: TL1 60 validation trades, 1.67% win rate, PF 0.0663, net -90.2821R, expectancy -1.5047R; TL2-A wick 9 trades, 0% wins, PF 0, net -13.5170R; TL2-A body 2 trades, 0% wins, PF 0, net -3.503R.
- These results reject only those tested variants/sample. They do not prove all trendline methods fail.
- Earlier Crab variants: TP1 69 trades, win 49.28%, PF 0.9715, net -1.088R, expectancy -0.0158R; TP2 68 trades, win 41.18%, PF 1.0596, net +2.5283R, expectancy +0.0372R. The latter edge is tiny and not sufficient to claim robust profitability.
- Prior cost model: 5 bps fee + 2 bps slippage per side; funding, spread and liquidity were not fully modelled.
- Dataset described in prior notes: training 2023–2024, validation 2025; 2026 holdout not used for optimization. Instrument was Binance BTCUSDT perpetual, not Octa MT5 and not XAUUSD.

## Audit priorities / next steps
1. Inspect the exact backtest engine and trade ledger, confirm no lookahead, intrabar stop/target collision policy, next-bar execution, spread, fee, slippage, funding, position sizing, and drawdown calculations.
2. Reproduce trendline TL1/TL2-A from immutable data and inspect individual trades, pivots and timestamps; test distinct, source-faithful trendline variants (3-touch, close-break, retest) as separate hypotheses.
3. Finish source extraction for the remainder of Four Candle Hammer and full Gartley exits before formalization.
4. Build a deduplicated strategy registry with canonical URL, source date, exact rules, assumptions, direction, timeframe and instrument scope.
5. Query Railway OpenAPI and health/status from a runtime that can reach the service; only then invoke API backtests. No MT5/XAUUSD claims from Binance data.
6. Continue with both long and short, real candle intervals, and separate out-of-sample evaluation. Do not optimize on the 2026 holdout.
7. Keep MT5 execution disabled; Octa demo connection is not established by this research checkpoint.
