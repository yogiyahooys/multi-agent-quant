"""Tests for the BB + RSI(2) historical backtester."""
from __future__ import annotations

import pytest

import validation.bb_rsi2_backtest as backtest


def _bars(count: int = 40) -> list[dict[str, float]]:
    return [
        {"open": 100.0, "high": 100.5, "low": 99.5, "close": 100.0}
        for _ in range(count)
    ]


def test_backtest_uses_next_bar_open_and_stop_loss(monkeypatch) -> None:
    rates = _bars()
    rates[25] = {"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0}
    rates[26] = {"open": 100.0, "high": 106.0, "low": 99.0, "close": 104.0}

    def fake_setup(history, **kwargs):
        if len(history) == 26:
            return {"status": "CONFIRMED", "action": "SELL", "invalidation_level": 105.0}
        return {"status": "NO_SETUP", "action": "HOLD"}

    monkeypatch.setattr(backtest, "evaluate_bb_rsi2_setup", fake_setup)
    result = backtest.run_bb_rsi2_backtest(rates, bollinger_period=20)

    assert result["metrics"]["trade_count"] == 1
    trade = result["trades"][0]
    assert trade["entry_index"] == 26
    assert trade["entry_price"] == 100.0
    assert trade["exit_reason"] == "stop_loss"
    assert trade["r_multiple"] < 0


def test_backtest_has_no_future_bar_fill(monkeypatch) -> None:
    rates = _bars(30)

    def fake_setup(history, **kwargs):
        if len(history) == 30:
            return {"status": "CONFIRMED", "action": "BUY", "invalidation_level": 95.0}
        return {"status": "NO_SETUP", "action": "HOLD"}

    monkeypatch.setattr(backtest, "evaluate_bb_rsi2_setup", fake_setup)
    result = backtest.run_bb_rsi2_backtest(rates)

    assert result["metrics"]["trade_count"] == 0


def test_backtest_rejects_invalid_risk_and_ohlc() -> None:
    with pytest.raises(ValueError):
        backtest.run_bb_rsi2_backtest(_bars(), risk_per_trade=0.05)
    invalid = _bars()
    invalid[0] = {"open": 100, "high": 99, "low": 101, "close": 100}
    with pytest.raises(ValueError):
        backtest.run_bb_rsi2_backtest(invalid)
