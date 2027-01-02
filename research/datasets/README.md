# Frozen Binance USD-M research datasets

All files in this folder are Binance USD-M market data snapshots. They are **not** MT5 broker history and must not be labelled XAUUSD data.

## TL1 engine-audit snapshot

- File: `binance_usdm_btcusdt_1h_2025-12-27T0100Z_to_2026-12-27T0000Z.csv`
- Instrument/timeframe: BTCUSDT perpetual, 1h.
- Bars: 8,760; continuous hourly opens.
- SHA-256: `fa68d1c01cf8210564652d09ed3325ab7bb84c91a9d6b155607d885f9d124fe6`
- Purpose: same-data comparison of legacy and remediated TL1 engine fills, fees, slippage and R accounting.
- This sample includes 2026 and was previously inspected. It is **audit-only**, not a clean holdout, and must not be used for strategy selection or parameter tuning.

## Pre-2026 train/validation snapshot

- File: `binance_usdm_btcusdt_1h_2023-01-01T0000Z_to_2025-12-26T2300Z.csv`
- Instrument/timeframe: BTCUSDT perpetual, 1h.
- Bars: 26,184; continuous hourly opens.
- SHA-256: `1ca6b4d1b174f70803c04241631c5c7297946ba478ecd01bcdacfc63a5f8707a`
- Train: 2023-01-01 00:00 UTC through 2024-12-31 23:00 UTC (17,544 bars).
- Validation: 2025-01-01 00:00 UTC through 2025-12-26 23:00 UTC (8,640 bars).
- 2025-12-27 onward is excluded because it overlaps the TL1 audit snapshot. No 2026 bars are present in this file.
- Purpose: frozen chronological evaluation of TL1, TL2-A and CRAB-A variants. No parameter search was performed.

## Data and cost limitations

- Source: Binance USD-M public kline data obtained through the connected Binance market-data source.
- Kline columns preserve open time, OHLC, base volume, close time, quote volume, trade count, taker-buy volumes and API ignore field.
- Backtests used 5 bps fee and 2 bps slippage per side.
- Funding and separate historical spread/order-book impact are not included; perpetual results are not fully costed.
