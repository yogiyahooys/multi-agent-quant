"""Public reference OHLCV data via Yahoo Finance's unofficial chart endpoint.

This feed is for research/visual reference only. It is not a broker quote,
a guaranteed real-time feed, or an execution connection.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import requests

YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
INTERVAL_SECONDS = {
    "1m": 60, "2m": 120, "5m": 300, "15m": 900, "30m": 1800,
    "60m": 3600, "90m": 5400, "1h": 3600, "1d": 86400,
}
ALLOWED_RANGES = {"1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "ytd", "max"}


def parse_yahoo_chart(payload: dict[str, Any], *, interval: str,
                      now: datetime | None = None,
                      include_incomplete: bool = False) -> list[dict[str, Any]]:
    """Normalize Yahoo chart JSON into ascending UTC OHLCV rows."""
    if interval not in INTERVAL_SECONDS:
        raise ValueError(f"Unsupported interval: {interval}")
    chart = payload.get("chart") or {}
    if chart.get("error"):
        error = chart["error"]
        raise RuntimeError(error.get("description") or str(error))
    results = chart.get("result") or []
    if not results:
        raise RuntimeError("Yahoo Finance returned no chart data")
    result = results[0]
    timestamps = result.get("timestamp") or []
    quotes = (result.get("indicators") or {}).get("quote") or []
    if not quotes:
        raise RuntimeError("Yahoo Finance response has no OHLCV quote block")
    quote = quotes[0]
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    now_epoch = now.timestamp()
    duration = INTERVAL_SECONDS[interval]
    rows: list[dict[str, Any]] = []
    fields = ("open", "high", "low", "close")
    for index, stamp in enumerate(timestamps):
        values = {field: (quote.get(field) or [])[index]
                  if index < len(quote.get(field) or []) else None
                  for field in fields}
        if any(value is None for value in values.values()):
            continue
        if not include_incomplete and float(stamp) + duration > now_epoch:
            continue
        volume_values = quote.get("volume") or []
        volume = volume_values[index] if index < len(volume_values) else None
        rows.append({
            "time": datetime.fromtimestamp(int(stamp), tz=timezone.utc).isoformat().replace("+00:00", "Z"),
            **{field: float(value) for field, value in values.items()},
            "tick_volume": int(volume) if volume is not None else 0,
        })
    return rows


def fetch_yahoo_chart(symbol: str = "XAUUSD=X", interval: str = "15m",
                      range_: str = "5d", timeout: int = 20,
                      include_incomplete: bool = False) -> dict[str, Any]:
    """Fetch reference candles and source metadata from Yahoo's public chart endpoint."""
    if not symbol or not symbol.strip():
        raise ValueError("symbol must not be empty")
    if interval not in INTERVAL_SECONDS:
        raise ValueError(f"Unsupported interval: {interval}")
    if range_ not in ALLOWED_RANGES:
        raise ValueError(f"Unsupported range: {range_}")
    url = YAHOO_CHART_URL.format(symbol=requests.utils.quote(symbol.strip(), safe=""))
    response = requests.get(
        url,
        params={"interval": interval, "range": range_, "includePrePost": "false"},
        headers={"User-Agent": "Mozilla/5.0 (compatible; multi-agent-quant/1.0)", "Accept": "application/json"},
        timeout=timeout,
    )
    response.raise_for_status()
    payload = response.json()
    rows = parse_yahoo_chart(payload, interval=interval, include_incomplete=include_incomplete)
    result = (payload.get("chart") or {}).get("result") or [{}]
    meta = result[0].get("meta") or {}
    return {
        "source": "Yahoo Finance public chart endpoint (unofficial)",
        "symbol_requested": symbol.strip(),
        "symbol_returned": meta.get("symbol"),
        "exchange_timezone": meta.get("exchangeTimezoneName"),
        "currency": meta.get("currency"),
        "interval": interval,
        "range": range_,
        "fetched_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "is_broker_feed": False,
        "real_time_guaranteed": False,
        "candles": rows,
    }
