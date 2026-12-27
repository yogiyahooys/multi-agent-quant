# TL1 / TL2-A / CRAB-A pre-2026 train-validation audit — 2026-12-27

## Scope and protocol

- Instrument: Binance USD-M BTCUSDT perpetual only.
- Timeframe: 1h.
- Dataset: `research/datasets/binance_usdm_btcusdt_1h_2023-01-01T0000Z_to_2025-12-26T2300Z.csv`
- SHA-256: `1ca6b4d1b174f70803c04241631c5c7297946ba478ecd01bcdacfc63a5f8707a`
- Total: 26,184 continuous hourly bars.
- Train: 2023-01-01 00:00 UTC through 2024-12-31 23:00 UTC (17,544 bars).
- Validation: 2025-01-01 00:00 UTC through 2025-12-26 23:00 UTC (8,640 bars).
- 2025-12-27 onward was excluded because it overlaps the previously inspected TL1 engine-audit sample. The initial full-2025 exploratory run was discarded and is not used for strategy selection.
- 2026 holdout: **not loaded or evaluated** by this workflow.
- No parameter search or tuning was performed. All listed variants were frozen before the run.

## Cost and execution assumptions

- Fee: 5 bps per side.
- Slippage: 2 bps per side, applied adversely to entry and exit fills.
- Fees are charged on simulated fill notionals; slippage is recorded separately.
- Same-bar stop/target ambiguity resolves stop-first; stop gaps fill at the adverse open.
- Funding and separate historical spread/order-book impact are excluded. Perpetual-futures results are therefore not fully costed.
- Binance data is not MT5 broker history and is not XAUUSD.

## Results — training 2023–2024

| Variant | Trades | Win rate | PF | Net R | Expectancy R/trade | Max DD R |
|---|---:|---:|---:|---:|---:|---:|
| TL1 legacy logic / remediated fills | 1 | 0.00% | 0.0000 | -0.8471 | -0.8471 | 0.8471 |
| TL2-A wick | 2 | 0.00% | 0.0000 | -3.6898 | -1.8449 | 3.6898 |
| TL2-A body | 7 | 0.00% | 0.0000 | -13.3017 | -1.9002 | 13.3017 |
| CRAB-A TP1 | 148 | 50.68% | 0.7492 | -19.3153 | -0.1305 | 22.4338 |
| CRAB-A TP2 | 139 | 41.01% | 0.6582 | -30.2223 | -0.2174 | 30.7507 |

## Results — validation 2025-01-01 through 2025-12-26

| Variant | Trades | Win rate | PF | Net R | Expectancy R/trade | Max DD R | 95% expectancy interval |
|---|---:|---:|---:|---:|---:|---:|---:|
| TL1 legacy logic / remediated fills | 60 | 1.67% | 0.0663 | -90.2821 | -1.5047 | 90.2821 | [-1.74335, -1.19955] |
| TL2-A wick | 9 | 0.00% | 0.0000 | -13.5170 | -1.5019 | 13.5170 | Not estimated (<20 trades) |
| TL2-A body | 2 | 0.00% | 0.0000 | -3.5030 | -1.7515 | 3.5030 | Not estimated (<20 trades) |
| CRAB-A TP1 | 69 | 49.28% | 0.9715 | -1.0880 | -0.0158 | 14.0806 | [-0.32106, 0.36480] |
| CRAB-A TP2 | 68 | 41.18% | 1.0596 | +2.5283 | +0.0372 | 13.2663 | [-0.34632, 0.53604] |

Expectancy intervals use a circular moving-block bootstrap (5-trade blocks, 2,000 replications, fixed seed). Win-rate intervals use Wilson 95% bounds. Intervals are descriptive; serial dependence and small samples limit inference.

## Interpretation

1. **TL1 is materially negative on this BTCUSDT 1h validation sample.** Its training count is only one trade, so this is not a stable cross-period estimate. Do not generalize this result to every trendline strategy or every instrument.
2. **TL2-A is too sparse to evaluate reliably** on this one instrument/timeframe: 9 wick trades and 2 body trades in validation, all losses. No confidence interval is reported for those small samples.
3. **CRAB-A TP1 is close to flat but still negative in validation**, and its expectancy interval spans zero.
4. **CRAB-A TP2 has a small positive validation point estimate**, but training is materially negative and the validation expectancy interval spans zero. This is not evidence of a repeatable edge and is not a basis to select TP2.
5. No variant is promoted, optimized, or approved for live execution. Results are research-only and specific to this Binance instrument/timeframe/sample.

## Ledger checks

- Every strategy ledger reconciles net R to filled-price P&L less fees; maximum absolute discrepancies are below (10^{-8}R).
- Funding is excluded; spread and liquidity impact are not modelled separately.
- TL2-A and CRAB-A are independent one-position-at-a-time research simulations. Overlapping signals are skipped.
- The 2026 holdout remains untouched for TL2-A and CRAB-A.

## Artifacts

- Workflow: https://github.com/yogiyahooys/multi-agent-quant/actions/runs/52056722677
- Validation artifact: https://github.com/yogiyahooys/multi-agent-quant/actions/runs/52056722677/artifacts/17954394165
- TL2 source specification: `research/specifications/tl2-tsg-trendline-2026-11-15.md`
- Crab source specification: `research/specifications/crab-harmonic-tsg-2018-02-14.md`

## Status and next gate

- Source specifications, code, no-lookahead tests, immutable datasets, and train/validation runs are complete for this one BTCUSDT 1h research scope.
- The strategy evidence is insufficient to claim an edge. Do not optimize parameters on validation or inspect 2026 until a broader, pre-registered research protocol is approved.
- Next useful research step is a multi-instrument/timeframe replication on Binance USD-M data with funding and spread/liquidity costs, not parameter tuning on this sample.
- No live orders, MT5 configuration changes, or Railway deployment were performed.
