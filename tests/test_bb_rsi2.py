"""Tests for the conservative BB + RSI(2) two-candle setup evaluator."""
from __future__ import annotations

from strategies.bb_rsi2 import evaluate_bb_rsi2_setup


def _flat_bars() -> list[dict[str, float]]:
    return [
        {"open": 100.0, "high": 100.2, "low": 99.8, "close": 100.0}
        for _ in range(20)
    ]


def test_short_requires_break_pullback_rejection_and_confirmation() -> None:
    rates = _flat_bars() + [
        {"open": 100, "high": 102.5, "low": 99.8, "close": 102},
        {"open": 102, "high": 103.5, "low": 101.8, "close": 103},
        {"open": 103, "high": 103.2, "low": 97.5, "close": 98},
        {"open": 98, "high": 108.5, "low": 97.8, "close": 108},
        {"open": 108, "high": 110, "low": 104, "close": 105},
        {"open": 105, "high": 105.2, "low": 102.5, "close": 103},
    ]

    result = evaluate_bb_rsi2_setup(rates)

    assert result["status"] == "CONFIRMED"
    assert result["action"] == "SELL"
    assert result["rsi2_at_pullback"] >= 65


def test_long_is_inverse_of_short_setup() -> None:
    rates = _flat_bars() + [
        {"open": 100, "high": 100.2, "low": 97.5, "close": 98},
        {"open": 98, "high": 98.2, "low": 96.5, "close": 97},
        {"open": 97, "high": 102.5, "low": 96.8, "close": 103},
        {"open": 103, "high": 103.2, "low": 92, "close": 93},
        {"open": 93, "high": 96, "low": 90, "close": 95},
        {"open": 95, "high": 97.5, "low": 94.8, "close": 97},
    ]

    result = evaluate_bb_rsi2_setup(rates)

    assert result["status"] == "CONFIRMED"
    assert result["action"] == "BUY"
    assert result["rsi2_at_pullback"] <= 35


def test_rejection_wick_without_next_candle_confirmation_is_hold() -> None:
    rates = _flat_bars() + [
        {"open": 100, "high": 102.5, "low": 99.8, "close": 102},
        {"open": 102, "high": 103.5, "low": 101.8, "close": 103},
        {"open": 103, "high": 103.2, "low": 97.5, "close": 98},
        {"open": 98, "high": 108.5, "low": 97.8, "close": 108},
        {"open": 108, "high": 110, "low": 104, "close": 105},
        {"open": 105, "high": 105.2, "low": 104.2, "close": 104.5},
    ]

    result = evaluate_bb_rsi2_setup(rates)

    assert result["status"] == "NO_SETUP"
    assert result["action"] == "HOLD"



def test_short_tp1_hint_uses_rsi2_at_or_below_35() -> None:
    from strategies.bb_rsi2 import evaluate_bb_rsi2_exit

    rates = [
        {"open": 100 - i, "high": 101 - i, "low": 98 - i, "close": 100 - i}
        for i in range(20)
    ]
    result = evaluate_bb_rsi2_exit(rates, "SELL")

    assert result["should_take_profit"] is True
    assert result["status"] == "TP1_REACHED"


def test_long_tp1_hint_uses_rsi2_at_or_above_65() -> None:
    from strategies.bb_rsi2 import evaluate_bb_rsi2_exit

    rates = [
        {"open": 100 + i, "high": 102 + i, "low": 99 + i, "close": 101 + i}
        for i in range(20)
    ]
    result = evaluate_bb_rsi2_exit(rates, "BUY")

    assert result["should_take_profit"] is True
    assert result["status"] == "TP1_REACHED"
