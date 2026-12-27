# Backtest engine remediation — 2026-12-27

## Branch and review
- Branch: `research/audit-backtest-engine-20261227`
- Pull request: https://github.com/yogiyahooys/multi-agent-quant/pull/1
- Changes remain isolated; not merged into `master`, not deployed to Railway, and no MT5 files/configuration were modified.
- Master has advanced by three documentation commits since the PR base; reconcile this base advance before merge.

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
- Latest completed PR checks on commit `988ffc02815b6ffca02935acd22938e81535b1be`: research-engine **29 passed in 0.30s** on Ubuntu / Python 3.12; repository-wide **97 passed, 1 skipped, 12 warnings in 1.16s** on Windows / Python 3.14.


## TL1 same-data engine replay

- Frozen dataset: `research/datasets/binance_usdm_btcusdt_1h_2025-12-27T0100Z_to_2026-12-27T0000Z.csv`
- Instrument/source: Binance BTCUSDT USD-M perpetual; this is not MT5 history and not XAUUSD.
- Period: 2025-12-27 01:00 UTC through 2026-12-27 00:00 UTC; **8,760 hourly bars**; all adjacent open times are exactly 3,600,000 ms apart.
- Raw CSV SHA-256: `fa68d1c01cf8210564652d09ed3325ab7bb84c91a9d6b155607d885f9d124fe6`
- Same-data replay workflow: https://github.com/yogiyahooys/multi-agent-quant/actions/runs/52056925927
- Replay artifact: https://github.com/yogiyahooys/multi-agent-quant/actions/runs/52056925927/artifacts/17954692297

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


## Pre-2026 TL1 / TL2-A / CRAB-A validation

- Clean dataset: `research/datasets/binance_usdm_btcusdt_1h_2023-01-01T0000Z_to_2025-12-26T2300Z.csv`; 26,184 continuous hourly bars; SHA-256 `1ca6b4d1b174f70803c04241631c5c7297946ba478ecd01bcdacfc63a5f8707a`.
- Train: 2023–2024, 17,544 bars. Validation: 2025-01-01 through 2025-12-26, 8,640 bars. The last five days of 2025 were excluded to avoid overlap with the previously inspected TL1 audit sample; the first exploratory full-2025 run was discarded.
- Workflow: https://github.com/yogiyahooys/multi-agent-quant/actions/runs/52056925927
- Artifact: https://github.com/yogiyahooys/multi-agent-quant/actions/runs/52056925927/artifacts/17954394165
- TL1 validation: 60 trades, 1.67% win rate, PF 0.0663, net -90.2821R, expectancy -1.5047R; 95% block-bootstrap expectancy interval [-1.74335, -1.19955].
- TL2-A wick: 9 validation trades, all losses; TL2-A body: 2 trades, all losses. Both are too sparse for a reliable edge estimate.
- CRAB-A TP1: 69 validation trades, PF 0.9715, net -1.0880R, expectancy -0.0158R; 95% block-bootstrap interval [-0.32106, 0.36480].
- CRAB-A TP2: 68 validation trades, PF 1.0596, net +2.5283R, expectancy +0.0372R; interval [-0.34632, 0.53604]. Training 2023–2024 was materially negative, so this small positive validation point estimate is not evidence of a repeatable edge.
- No variant is selected or optimized. 2026 was not loaded/evaluated in this workflow. Ledger reconciliation passed for every strategy.
- Detailed results: `research/audits/2026-12-27-tl2-crab-pre2026-validation.md`.

## Known limitations still open
- Funding is not modelled. Binance USD-M perpetual results are therefore not fully costed.
- Spread/liquidity impact is not modelled separately from configured slippage.
- Generic OHLC engine validates time order but does not yet enforce expected interval continuity; the replay pipeline must check it.
- Trendline trade ledger should be independently reconciled against quote-currency P&L and position size before accepting R-based results.
- One invalid setup that had been producing approximately -7R was confirmed: stop equalled the reference entry, and only entry slippage manufactured positive risk. It is now rejected. Other historical -9R/-10R trades from other datasets still require their original ledgers for exact diagnosis; narrow stops and high cost/R are a demonstrated risk.
- TL1 same-data replay and TL1/TL2-A/CRAB-A pre-2026 train/validation runs are complete for this one Binance BTCUSDT 1h scope. They do not establish a general edge across symbols/timeframes. Do not substitute Binance candles for MT5 broker history or XAUUSD.
- Cloudflare's PR preview bot reported a failed build and "Not deployed" for commit `7ef8c6d`. This is separate from the successful GitHub Actions tests and Railway service; the Cloudflare preview failure has not been diagnosed.

## Next steps
1. CI is complete and green. Review the two-commit base-branch advance (the two commits add/update the Crab source specification) and diagnose the Cloudflare preview failure before any merge that could trigger production integration hooks.
2. Merge only after deployment-trigger implications are understood and approved.
3. Deploy the reviewed research API separately; verify health, research-only status and OpenAPI before using the endpoint.
4. TL1 replay, immutable dataset hashing, interval continuity, strategy unit tests and pre-2026 train/validation are complete for BTCUSDT 1h.
5. Results show no reliable positive edge; next research step is a pre-registered multi-instrument/timeframe replication with funding and spread/liquidity costs, not parameter tuning on the current validation set.
6. Keep 2026 sealed for TL2-A/CRAB-A until the broader protocol is frozen. No live trading.
