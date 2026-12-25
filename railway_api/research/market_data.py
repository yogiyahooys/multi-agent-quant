from __future__ import annotations

from typing import Any

import httpx

BASE_URL = "https://fapi.binance.com"


async def fetch_futures_klines(
    symbol: str = "BTCUSDT",
    interval: str = "5m",
    limit: int = 1000,
) -> list[dict[str, Any]]:
    allowed_intervals = {"1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d"}
    symbol = symbol.upper().strip()
    if not symbol.isalnum() or not 5 <= len(symbol) <= 20:
        raise ValueError("Invalid symbol")
    if interval not in allowed_intervals:
        raise ValueError("Unsupported interval")
    if not 10 <= limit <= 1000:
        raise ValueError("limit must be between 10 and 1000")

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.get(
            f"{BASE_URL}/fapi/v1/klines",
            params={"symbol": symbol, "interval": interval, "limit": limit},
        )
        response.raise_for_status()
        raw = response.json()

    return [
        {
            "time": int(row[0]),
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
            "volume": float(row[5]),
            "close_time": int(row[6]),
        }
        for row in raw
    ]
