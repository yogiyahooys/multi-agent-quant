"""Tests for public Yahoo Finance OHLCV normalization."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from data.public_market_data import parse_yahoo_chart


def _payload():
    return {
        "chart": {
            "result": [{
                "timestamp": [1000, 1900, 2800],
                "meta": {"symbol": "XAUUSD=X"},
                "indicators": {"quote": [{
                    "open": [10, 11, None],
                    "high": [12, 13, 14],
                    "low": [9, 10, 11],
                    "close": [11, 12, 13],
                    "volume": [100, 200, 300],
                }]},
            }],
            "error": None,
        }
    }


def test_parse_keeps_only_completed_valid_candles():
    rows = parse_yahoo_chart(
        _payload(), interval="15m",
        now=datetime.fromtimestamp(2800, tz=timezone.utc),
    )
    assert len(rows) == 2
    assert rows[0]["open"] == 10.0
    assert rows[1]["tick_volume"] == 200
    assert rows[0]["time"].endswith("Z")


def test_parse_can_include_forming_candle_but_skips_null_ohlc():
    rows = parse_yahoo_chart(
        _payload(), interval="15m",
        now=datetime.fromtimestamp(2800, tz=timezone.utc),
        include_incomplete=True,
    )
    assert len(rows) == 2


def test_parse_rejects_bad_interval_and_empty_result():
    with pytest.raises(ValueError):
        parse_yahoo_chart(_payload(), interval="3m")
    with pytest.raises(RuntimeError):
        parse_yahoo_chart({"chart": {"result": [], "error": None}}, interval="15m")


def test_parse_surfaces_provider_error():
    payload = {"chart": {"result": None, "error": {"description": "bad symbol"}}}
    with pytest.raises(RuntimeError, match="bad symbol"):
        parse_yahoo_chart(payload, interval="15m")
