import pytest

from research.strategies.crab_harmonic import (
    _confirmed_patterns,
    _confirmed_pivots,
    run_crab_harmonic,
)


def bearish_candles():
    candles = [
        {"open": 110.0, "high": 111.0, "low": 109.0, "close": 110.0, "time": i}
        for i in range(30)
    ]
    # X-Low 100 -> A-High 120 -> B-Low 108 -> C-High 115.2
    candles[2].update({"low": 100.0})
    candles[6].update({"high": 120.0})
    candles[10].update({"low": 108.0})
    candles[14].update({"high": 115.2})
    # D PRZ starts at 2.24 * AB = 142.08; entry is next open.
    candles[18].update({"open": 110.0, "high": 142.2, "low": 109.0, "close": 120.0})
    candles[19].update({"open": 140.0, "high": 141.0, "low": 139.0, "close": 140.0})
    candles[20].update({"open": 130.0, "high": 140.0, "low": 125.0, "close": 130.0})
    candles[21].update({"open": 125.0, "high": 130.0, "low": 119.0, "close": 125.0})
    return candles


def bullish_candles():
    candles = [
        {"open": 190.0, "high": 191.0, "low": 189.0, "close": 190.0, "time": i}
        for i in range(30)
    ]
    # X-High 200 -> A-Low 180 -> B-High 192 -> C-Low 184.8
    candles[2].update({"high": 200.0})
    candles[6].update({"low": 180.0})
    candles[10].update({"high": 192.0})
    candles[14].update({"low": 184.8})
    # Bullish D PRZ starts at 157.92.
    candles[18].update({"open": 190.0, "high": 191.0, "low": 157.8, "close": 180.0})
    candles[19].update({"open": 160.0, "high": 161.0, "low": 159.0, "close": 160.0})
    candles[20].update({"open": 170.0, "high": 175.0, "low": 160.0, "close": 170.0})
    return candles


def test_bearish_crab_geometry_and_confirmation_are_causal():
    candles = bearish_candles()
    pivots = _confirmed_pivots(candles, left=2, right=2)
    assert any(p.index == 14 and p.confirmation_index == 16 and p.kind == "H" for p in pivots)

    patterns = _confirmed_patterns(candles, 2, 2, 0.03)
    pattern = next(p for p in patterns if p.side == "SHORT")
    assert (pattern.x.index, pattern.a.index, pattern.b.index, pattern.c.index) == (2, 6, 10, 14)
    assert pattern.confirmation_index == 16
    assert pattern.ratio_ab_xa == pytest.approx(0.6)
    assert pattern.ratio_bc_ab == pytest.approx(0.6)


def test_bearish_crab_enters_after_prz_confirmation_and_tp1_reconciles():
    result = run_crab_harmonic(bearish_candles(), take_profit_mode="tp1")
    assert result["trade_count"] == 1
    trade = result["trades"][0]
    assert trade["side"] == "SHORT"
    assert trade["c_confirmation_index"] == 16
    assert trade["signal_index"] == 18
    assert trade["entry_index"] == 19
    assert trade["d_entry_reference"] == pytest.approx(142.08)
    assert trade["ratio_cd_ab"] == pytest.approx(2.24)
    assert trade["exit_reason"] == "target_tp1"
    filled_pnl_r = (trade["entry_fill_price"] - trade["exit_fill_price"]) / trade["initial_risk"]
    assert trade["net_r"] == pytest.approx(filled_pnl_r - trade["fee_r"], abs=1e-9)


def test_bearish_crab_tp2_is_separate_full_exit_variant():
    result = run_crab_harmonic(bearish_candles(), take_profit_mode="tp2")
    assert result["trade_count"] == 1
    trade = result["trades"][0]
    assert trade["target_price"] == pytest.approx(120.0)
    assert trade["exit_reason"] == "target_tp2"
    assert trade["exit_index"] == 21


def test_bullish_crab_is_inverse_geometry():
    result = run_crab_harmonic(bullish_candles(), take_profit_mode="tp1")
    assert result["trade_count"] == 1
    trade = result["trades"][0]
    assert trade["side"] == "LONG"
    assert trade["x_index"] == 2
    assert trade["a_index"] == 6
    assert trade["b_index"] == 10
    assert trade["c_index"] == 14
    assert trade["d_entry_reference"] == pytest.approx(157.92)
    assert trade["exit_reason"] == "target_tp1"


def test_same_bar_stop_and_target_resolves_stop_first():
    candles = bearish_candles()
    candles[20].update({"open": 140.0, "high": 160.0, "low": 120.0, "close": 140.0})
    result = run_crab_harmonic(candles, take_profit_mode="tp1")
    trade = result["trades"][0]
    assert trade["exit_reason"] == "stop"
    assert trade["stop_gap"] is False
    assert trade["exit_reference_price"] == pytest.approx(trade["stop_price"])


def test_stop_gap_uses_adverse_open():
    candles = bearish_candles()
    candles[20].update({"open": 160.0, "high": 162.0, "low": 159.0, "close": 160.0})
    result = run_crab_harmonic(candles, take_profit_mode="tp1")
    trade = result["trades"][0]
    assert trade["exit_reason"] == "stop"
    assert trade["stop_gap"] is True
    assert trade["exit_reference_price"] == 160.0
    assert trade["exit_fill_price"] > 160.0


def test_reference_stop_must_be_beyond_entry_not_only_fill():
    candles = bearish_candles()
    candles[19].update({"open": 160.0, "high": 161.0, "low": 159.0, "close": 160.0})
    result = run_crab_harmonic(candles, take_profit_mode="tp1")
    assert result["trade_count"] == 0
    assert result["skipped_signals"]["invalid_risk"] == 1


def test_ratio_tolerance_is_validated_and_applied():
    candles = bearish_candles()
    with pytest.raises(ValueError, match="finite and nonnegative"):
        run_crab_harmonic(candles, ratio_tolerance=-0.01)


def test_crab_rejects_prz_signal_if_stop_was_already_breached_before_entry():
    candles = bearish_candles()
    candles[18].update({"high": 160.0})
    result = run_crab_harmonic(candles, take_profit_mode="tp1")
    assert result["trade_count"] == 0
    assert result["skipped_signals"]["invalid_risk"] == 1
