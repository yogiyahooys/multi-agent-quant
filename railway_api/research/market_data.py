from __future__ import annotations

from typing import Any
import time

import httpx

BASE_URL = "https://fapi.binance.com"
ALLOWED_INTERVALS = {"1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d"}


async def fetch_futures_klines(
    symbol: str = "BTCUSDT",
    interval: str = "5m",
    limit: int = 1000,
) -> list[dict[str, Any]]:
    if not 10 <= limit <= 1000:
        raise ValueError("limit must be between 10 and 1000")
    return await fetch_futures_klines_range(symbol, interval, limit)


async def fetch_futures_klines_range(
    symbol: str,
    interval: str,
    limit: int = 1000,
    start_ms: int | None = None,
    end_ms: int | None = None,
) -> list[dict[str, Any]]:
    symbol = symbol.upper().strip()
    if not symbol.isalnum() or not 5 <= len(symbol) <= 20:
        raise ValueError("Invalid symbol")
    if interval not in ALLOWED_INTERVALS:
        raise ValueError("Unsupported interval")
    if not 10 <= limit <= 1000:
        raise ValueError("limit must be between 10 and 1000")

    params: dict[str, Any] = {"symbol": symbol, "interval": interval, "limit": limit}
    if start_ms is not None:
        params["startTime"] = start_ms
    if end_ms is not None:
        params["endTime"] = end_ms
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(f"{BASE_URL}/fapi/v1/klines", params=params)
        response.raise_for_status()
        raw = response.json()
    return [
        {"time": int(r[0]), "open": float(r[1]), "high": float(r[2]),
         "low": float(r[3]), "close": float(r[4]), "volume": float(r[5]),
         "close_time": int(r[6])}
        for r in raw
    ]


async def fetch_futures_history(
    symbol: str, interval: str, days: int, max_bars: int = 10000
) -> list[dict[str, Any]]:
    if not 1 <= days <= 365:
        raise ValueError("days must be between 1 and 365")
    if not 100 <= max_bars <= 20000:
        raise ValueError("max_bars must be between 100 and 20000")
    now_ms = int(time.time() * 1000)
    cursor = now_ms - days * 86_400_000
    rows: list[dict[str, Any]] = []
    async with httpx.AsyncClient(timeout=20.0) as client:
        while cursor < now_ms and len(rows) < max_bars:
            params = {"symbol": symbol.upper(), "interval": interval, "startTime": cursor,
                      "endTime": now_ms, "limit": min(1000, max_bars - len(rows))}
            response = await client.get(f"{BASE_URL}/fapi/v1/klines", params=params)
            response.raise_for_status()
            batch = response.json()
            if not batch:
                break
            rows.extend([
                {"time": int(r[0]), "open": float(r[1]), "high": float(r[2]),
                 "low": float(r[3]), "close": float(r[4]), "volume": float(r[5]),
                 "close_time": int(r[6])}
                for r in batch
            ])
            next_cursor = int(batch[-1][0]) + 1
            if next_cursor <= cursor:
                break
            cursor = next_cursor
            if len(batch) < 1000:
                break
    unique = {row["time"]: row for row in rows}
    return [unique[key] for key in sorted(unique)]
