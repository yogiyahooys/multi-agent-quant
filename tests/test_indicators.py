"""Tests for standard Wilder RSI and multi-period indicator snapshots."""
from __future__ import annotations

from tools.indicators import calculate_rsi, compute_indicators


def test_rsi_returns_100_for_only_gains() -> None:
    assert calculate_rsi([1, 2, 3, 4], 2) == 100.0


def test_rsi_returns_zero_for_only_losses() -> None:
    assert calculate_rsi([4, 3, 2, 1], 2) == 0.0


def test_rsi_uses_wilder_smoothing() -> None:
    # Initial averages are 0.5/0.5; the final +1 is Wilder-smoothed to 0.75/0.25.
    assert calculate_rsi([1, 2, 1, 2], 2) == 75.0


def test_compute_indicators_exposes_rsi2_without_removing_legacy_rsi() -> None:
    rates = [{"close": float(value)} for value in range(1, 31)]
    result = compute_indicators(
        rates,
        {"rsi_period": 14, "rsi_periods": [2, 14], "bollinger": {"period": 20, "stddev": 2}},
    )

    assert result["rsi"] == 100.0
    assert result["rsi_by_period"]["2"] == 100.0
    assert result["rsi_by_period"]["14"] == 100.0
    assert set(result["bollinger"]) == {"mid", "upper", "lower"}
