# Backtest engine remediation — 2026-12-27

## Branch and review
- Branch: `research/audit-backtest-engine-20261227`
- Pull request: https://github.com/yogiyahooys/multi-agent-quant/pull/1
- Changes remain isolated; not merged into `master`, not deployed to Railway, and no MT5 files/configuration were modified.

## Engine changes
1. Generic OHLC engine now applies adverse entry and exit fills explicitly.
2. Fees are charged on simulated fill notionals; slippage is separately recorded from reference prices to avoid double counting.
3. Stop gap-through fills at the worse opening price plus adverse slippage.
4. Same-bar stop and target ambiguity remains conservative: stop first.
5. Ledger now records reference/fill prices, stop, actual initial risk, gross R, fee R, slippage R, total cost R, net R and stop-gap flag.
6. OHLC consistency and strictly increasing unique timestamps (when present) are validated.
7. Trendline engine uses the same explicit fill, fee and stop-gap treatment; reports skipped invalid/tiny-risk signals. Minimum stop-distance thresholds are configurable but default to zero so no signals are silently filtered.
8. Trendline pivot anchors remain unavailable until right-side confirmation; regression tests cover confirmation timing.

## CI evidence
- Research engine test job at commit `1a0e542d4e8e4873ee3a24067dfdc5e0d041d4ca`: **13 passed in 0.33s** on Ubuntu / Python 3.12.
- This includes synthetic trendline retest + adverse stop-gap test, generic long/short stop gaps, same-bar stop-first, cost separation, malformed OHLC, duplicate timestamps, invalid risk, pivot confirmation, API stop-filter contract, and research-only safety mode.
- Repository-wide workflow at commit `f0aa9d4d6d1d8737b691a8744298ae754209b755`: **79 passed, 1 skipped in 1.19s** on Windows / Python 3.14. The previous collection error was fixed by adding `PYTHONPATH: railway_api`. The latest rerun including the API filter contract test is running.

## Known limitations still open
- Funding is not modelled. Binance USD-M perpetual results are therefore not fully costed.
- Spread/liquidity impact is not modelled separately from configured slippage.
- Generic OHLC engine validates time order but does not yet enforce expected interval continuity.
- Trendline trade ledger should be independently reconciled against quote-currency P&L and position size before accepting R-based results.
- The exact root cause of historical -9R/-10R stops is not yet confirmed by replaying the original trade ledger. Tiny initial stop distance is a plausible driver, not a proven diagnosis.
- No new strategy performance backtest was run after this engine change. Existing TL1 results remain legacy results and must not be compared directly to new-engine results without a same-data replay.

## Next steps
1. Wait for repository-wide CI; fix any failures attributable to the PR.
2. Merge only after checks pass and review is complete.
3. Deploy the reviewed research API separately; verify /health, /api/v1/status, and OpenAPI before calling the new endpoint.
4. Replay TL1 on the exact immutable Binance candle dataset with both legacy and new engines; compare each trade's fills, risk denominator, fees, slippage and stop-gap handling.
5. Only after ledger reconciliation, freeze TL2 and CRAB-A specifications and run training/validation tests. Do not inspect or optimize on the 2026 holdout.
