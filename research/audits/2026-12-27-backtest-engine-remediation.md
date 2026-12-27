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
7. Trendline engine uses the same explicit fill, fee and stop-gap treatment; reports skipped invalid/tiny-risk signals. A short is rejected if its stop is not beyond the reference entry price, even if adverse entry slippage would otherwise create a positive fill-to-stop distance. Minimum stop-distance thresholds compare the reference stop distance and remain configurable (default zero).
8. Trendline pivot anchors are usable only after right-side confirmation; regression tests cover confirmation timing.
9. Follow-up review hardened generic signal parsing: fractional values such as 1.5 are rejected instead of being silently truncated to 1, and malformed stop/target inputs are counted as skipped signals.

## CI evidence
- Previous completed research-engine run at commit `098068af5a860fa1c8745caad51c5658c45cba53`: **13 tests passed** on Ubuntu / Python 3.12.
- Previous repository-wide run at commit `f0aa9d4d6d1d8737b691a8744298ae754209b755`: **79 passed, 1 skipped** on Windows / Python 3.14.
- After adding the API requirements to the full-suite workflow, latest CI at commit `849e9efe4b099f904b1605cb838b57a0460e6d1d` completed successfully: unit-test job **success** and research-engine job **success**.
- Latest completed PR checks on commit `bbbeccc5495ecfa80516bd9a918d17e489029d60`: research-engine **15 passed in 0.30s** on Ubuntu / Python 3.12; repository-wide **83 passed, 1 skipped, 12 warnings in 0.85s** on Windows / Python 3.14.


## TL1 same-data engine replay

- Frozen dataset: `research/datasets/binance_usdm_btcusdt_1h_2025-12-27T0100Z_to_2026-12-27T0000Z.csv`
- Instrument/source: Binance BTCUSDT USD-M perpetual; this is not MT5 history and not XAUUSD.
- Period: 2025-12-27 01:00 UTC through 2026-12-27 00:00 UTC; **8,760 hourly bars**; all adjacent open times are exactly 3,600,000 ms apart.
- Raw CSV SHA-256: `fa68d1c01cf8210564652d09ed3325ab7bb84c91a9d6b155607d885f9d124fe6`
- Same-data replay workflow: https://github.com/yogiyahooys/multi-agent-quant/actions/runs/52055521402
- Replay artifact: https://github.com/yogiyahooys/multi-agent-quant/actions/runs/52055521402/artifacts/17954193016

| Metric | Legacy engine | Remediated engine |
|---|---:|---:|
| Trades | 60 | 60 |
| Win rate | 3.33% | 3.33% |
| Profit factor | 0.1324 | 0.1659 |
| Net result | -112.756R | -83.1609R |
| Expectancy | -1.8793R/trade | -1.3860R/trade |
| Max drawdown | 118.235R | 88.3425R |
| Fees + slippage | 74.2104R | 51.0692R |
| Stop gaps | not modelled | 0 |

- All 60 entry indices match between engines. The initial remediated replay showed 61 trades because a setup whose stop equalled its reference entry was accepted only due to entry slippage. The engine now rejects it and counts one `invalid_risk` signal; the corrected replay is 60 trades on both engines.
- The corrected ledger independently reconciles net R to filled-price P&L less fees; maximum absolute reconciliation difference is approximately `2.55e-13 R`.
- The corrected sample still contains very narrow stops: reference stop-distance median **0.2457%**, 10th percentile **0.0455%**, minimum **0.0144%**; 11/60 trades are below 0.10% and 26/60 below 0.20%. No minimum threshold was selected from this sample; thresholds remain zero until training/validation evidence supports a pre-registered choice.
- The replay is an engine audit only. This 2026-containing sample was previously inspected, is **not a clean holdout**, and must not be used to tune TL1/TL2/Crab parameters. The strategy remains strongly negative even after the engine fix.
- Funding and separate spread/liquidity impact remain excluded, so the replay is not fully costed for perpetual futures.

## Known limitations still open
- Funding is not modelled. Binance USD-M perpetual results are therefore not fully costed.
- Spread/liquidity impact is not modelled separately from configured slippage.
- Generic OHLC engine validates time order but does not yet enforce expected interval continuity; the replay pipeline must check it.
- Trendline trade ledger should be independently reconciled against quote-currency P&L and position size before accepting R-based results.
- One invalid setup that had been producing approximately -7R was confirmed: stop equalled the reference entry, and only entry slippage manufactured positive risk. It is now rejected. Other historical -9R/-10R trades from other datasets still require their original ledgers for exact diagnosis; narrow stops and high cost/R are a demonstrated risk.
- TL1 same-data replay is now complete for this one Binance BTCUSDT 1h sample. It is not an OOS strategy validation and does not replace the broader multi-instrument 2020–2025 study. Do not substitute Binance candles for MT5 broker history or XAUUSD.
- Cloudflare's PR preview bot reported a failed build and "Not deployed" for commit `7ef8c6d`. This is separate from the successful GitHub Actions tests and Railway service; the Cloudflare preview failure has not been diagnosed.

## Next steps
1. CI is complete and green. Review the two-commit base-branch advance (the two commits add/update the Crab source specification) and diagnose the Cloudflare preview failure before any merge that could trigger production integration hooks.
2. Merge only after deployment-trigger implications are understood and approved.
3. Deploy the reviewed research API separately; verify health, research-only status and OpenAPI before using the endpoint.
4. TL1 same-data replay, immutable data hashing, interval continuity and R-ledger reconciliation are complete for BTCUSDT 1h.
5. Correct and freeze the Crab geometry/specification; implement TL2-A and CRAB-A with confirmed-pivot/no-lookahead tests.
6. Acquire a separate pre-2026 training/validation dataset (do not use the 2026-containing audit sample to select parameters), then test both strategies chronologically. Keep any untouched holdout sealed until rules and parameters are frozen.
