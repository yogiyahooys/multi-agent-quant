# Backtest engine remediation — 2026-12-27

## Branch and review
- Branch: `research/audit-backtest-engine-20261227`
- Pull request: https://github.com/yogiyahooys/multi-agent-quant/pull/1
- Changes remain isolated; not merged into `master`, not deployed to Railway, and no MT5 files/configuration were modified.
- At the last repository comparison, master had advanced by two commits since the PR base. Recheck/reconcile this before merge.

## Engine changes
1. Generic OHLC engine applies adverse entry and exit fills explicitly.
2. Fees are charged on simulated fill notionals; slippage is separately recorded from reference prices to avoid double counting.
3. Stop gap-through fills at the worse opening price plus adverse slippage.
4. Same-bar stop and target ambiguity resolves conservatively: stop first.
5. Ledger records reference/fill prices, stop, actual initial risk, gross R, fee R, slippage R, total cost R, net R and stop-gap flag.
6. OHLC consistency and strictly increasing unique timestamps (when present) are validated.
7. Trendline engine uses the same explicit fill, fee and stop-gap treatment; reports skipped invalid/tiny-risk signals. Minimum stop-distance thresholds are configurable and default to zero.
8. Trendline pivot anchors are usable only after right-side confirmation; regression tests cover confirmation timing.
9. Follow-up review hardened generic signal parsing: fractional values such as 1.5 are rejected instead of being silently truncated to 1, and malformed stop/target inputs are counted as skipped signals.

## CI evidence
- Previous completed research-engine run at commit `098068af5a860fa1c8745caad51c5658c45cba53`: **13 tests passed** on Ubuntu / Python 3.12.
- Previous repository-wide run at commit `f0aa9d4d6d1d8737b691a8744298ae754209b755`: **79 passed, 1 skipped** on Windows / Python 3.14.
- After adding the API requirements to the full-suite workflow, latest CI at commit `849e9efe4b099f904b1605cb838b57a0460e6d1d` completed successfully: unit-test job **success** and research-engine job **success**.
- Latest head after the added regression test: research-engine **14 passed in 0.32s** on Ubuntu / Python 3.12; repository-wide **82 passed, 1 skipped, 12 warnings in 0.88s** on Windows / Python 3.14. Both PR checks completed successfully on commit `7ef8c6d283b6e08d6b76b5cb46e83c53300305a2`.

## Known limitations still open
- Funding is not modelled. Binance USD-M perpetual results are therefore not fully costed.
- Spread/liquidity impact is not modelled separately from configured slippage.
- Generic OHLC engine validates time order but does not yet enforce expected interval continuity; the replay pipeline must check it.
- Trendline trade ledger should be independently reconciled against quote-currency P&L and position size before accepting R-based results.
- The exact root cause of historical -9R/-10R stops is not yet confirmed by replaying the original trade ledger. Tiny initial stop distance is a plausible driver, not a proven diagnosis.
- No new strategy performance backtest has been run after this engine change. Existing TL1 results remain legacy results and must not be compared directly to new-engine results without a same-data replay.
- No candle dataset was found in the repository tree during this audit. A previous inventory records a BTCUSDT 1h Binance USD-M 365-day API run (8,760 bars), but the raw candle file/hash was not persisted; that result is not a reproducible immutable dataset. Do not substitute Binance candles for MT5 broker history or XAUUSD.
- Cloudflare's PR preview bot reported a failed build and "Not deployed" for commit `7ef8c6d`. This is separate from the successful GitHub Actions tests and Railway service; the Cloudflare preview failure has not been diagnosed.

## Next steps
1. CI is complete and green. Review the two-commit base-branch advance (the two commits add/update the Crab source specification) and diagnose the Cloudflare preview failure before any merge that could trigger production integration hooks.
2. Merge only after deployment-trigger implications are understood and approved.
3. Deploy the reviewed research API separately; verify health, research-only status and OpenAPI before using the endpoint.
4. Acquire and freeze a documented Binance USD-M candle dataset for a named Binance symbol/timeframe; hash the raw data and verify interval continuity.
5. Replay TL1 on the exact immutable dataset with both legacy and new engines; compare each trade's fills, risk denominator, fees, slippage and stop-gap handling.
6. Reconcile the ledger to quote-currency P&L and size. Then freeze TL2 and CRAB-A specifications and run chronological train/validation tests. Keep the 2026 holdout sealed; do not optimize on it.
