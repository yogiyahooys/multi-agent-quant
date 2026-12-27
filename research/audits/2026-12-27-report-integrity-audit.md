# Research quality-control audit — 2026-12-27

## Purpose
Correct the status language and define the minimum checks required before any strategy result is treated as trustworthy. This document supplements the daily inventory; it does not overwrite it, alter MT5 configuration, or claim a strategy has an edge.

## Repository inspection
- Repository: `yogiyahooys/multi-agent-quant`
- Default branch observed: `master`
- The daily inventory exists at `research/automation_runs/2026-12-27-daily-inventory.md`.
- The repository tree and the daily inventory were fetched through the connected GitHub integration during this audit.

## Corrections to the user-facing summary
1. The inventory's own evidence says Railway cloud-agent automatic GitHub push still returns HTTP 403. A separate GitHub Contents API commit may succeed; these are different write paths. Do not describe the Railway agent's automatic push as fixed.
2. The inventory records a successful live Railway `/health`, `/api/v1/status`, and OpenAPI check, while an earlier paragraph says a browser fetch of those endpoints failed. These statements may describe different attempts, but the evidence trail is not sufficiently explicit. Until request timestamps, exact host, response status, and response body are attached, report the API status as **reported in the prior run log; not independently revalidated in this audit**.
3. The latest BTCUSDT 1h trendline result is a research observation, not a valid performance verdict yet. The reported 60 trades, 3.33% win rate, PF 0.1279, net -113.3406R, expectancy -1.889R/trade, max drawdown 118.235R, and 74.2108R costs are preserved as reported numbers. They are not independently recalculated here.
4. Stop outcomes around -9.68R and -10.72R are a critical engine/specification warning. Do not compare R-based performance across strategies until the initial risk denominator, position sizing, stop-gap/slippage treatment, and realized P&L normalization are traced trade by trade.
5. Prior multi-year TL1 results and the fresh one-year BTCUSDT 1h result are different samples/configurations. Do not merge them or call the latter an out-of-sample result.
6. All Binance USD-M Futures results must remain labelled Binance data. They are not MT5 broker data and do not validate XAUUSD.

## Mandatory backtest-engine audit checklist
- [ ] Trace one winning and every losing trade from signal candle through fill, quantity, fees, slippage, exit, and realized P&L.
- [ ] Define initial risk in quote currency and R denominator before entry; reject zero, tiny, negative, or non-finite denominators.
- [ ] Reconcile gross P&L, entry/exit fees, slippage, funding (if applicable), net P&L, and R for every trade.
- [ ] Verify stop gaps and candle-touch ordering. If stop and target are both touched within one OHLC bar and intrabar data is unavailable, apply a conservative deterministic rule and document it.
- [ ] Verify no forming candle is used; signals become actionable only after candle close.
- [ ] Verify pivot confirmation delay and trendline anchors use only information available at the decision time.
- [ ] Verify no future swing point, future high/low, or retrospectively redrawn line leaks into a signal.
- [ ] Verify duplicate signals, overlapping positions, cooldowns, and portfolio concurrency rules.
- [ ] Verify data timestamps, missing bars, duplicate bars, symbol mapping, contract type, and pagination completeness.
- [ ] Add unit tests for fees, slippage, gap-through-stop, simultaneous stop/target, partial exits, and R normalization.
- [ ] Recompute equity curve, drawdown, PF, expectancy, and trade count independently from the trade ledger.

## Source-faithful strategy formalization gates
For each strategy version, keep separate fields for:
- Source URL, title, publication/update date, and exact source wording/rule.
- Source-stated instruments, timeframe, entry, invalidation/stop, targets, exits, and filters.
- Ambiguities and contradictions in the article.
- Mechanical assumptions added for coding (pivot algorithm, tolerance, confirmation, fill convention, costs, partial exits).
- Versioned no-lookahead specification and unit tests.

Never silently fill missing source rules. A discretionary source is not backtest-ready until its mechanical variant is explicitly labelled as an assumption.

## Next execution order
1. **P0 — Trendline engine audit:** inspect the exact endpoint implementation and trade ledger; explain the outsized -R stops before running more trendline variants.
2. **P1 — Trendline TL2 specification:** separately formalize the 2026-11-15 article's two-point drawing / third-touch confirmation and break-retest rules. Do not mutate TL1.
3. **P2 — Crab baseline:** implement only after swing/pivot confirmation, PRZ tolerance, entry timing, stop sequence, partial exits, and conservative intrabar ordering are specified. Label every non-source choice.
4. **P3 — Expand deduplicated TSG inventory:** maintain canonical URL, normalized title, source date, strategy family, and duplicate/variant relationship.
5. **P4 — Holdout discipline:** freeze rules and parameters using training/validation only; do not inspect or optimize against the 2026 holdout.

## Current honest status
- Inventory and partial source extraction: **in progress**.
- Trendline TL1: **not accepted; engine audit unresolved**.
- TL2: **not yet implemented**.
- Crab: **source extraction partial; no fresh backtest claimed**.
- Railway API: **prior run log reports a working research-only API and trendline-only backtest endpoint; not independently revalidated in this audit**.
- GitHub persistence: **GitHub integration can write files; Railway cloud-agent automatic push 403 remains unresolved**.
- Live trading: **not authorized and not performed**.
