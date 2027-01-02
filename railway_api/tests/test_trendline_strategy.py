import pytest

from research.strategies.trendline_break_retest import _pivot_lows, run_trendline_break_retest


def test_pivot_is_only_confirmed_after_right_side_bars():
    candles = [
        {"low": 5}, {"low": 4}, {"low": 2}, {"low": 4}, {"low": 5},
        {"low": 6}, {"low": 5},
    ]
    pivots = _pivot_lows(candles, left=2, right=2)
    assert (2, 4) in pivots
    assert all(confirm == pivot + 2 for pivot, confirm in pivots)


def test_pivot_rejects_zero_confirmation_window():
    with pytest.raises(ValueError, match=">= 1"):
        _pivot_lows([{"low": 1}, {"low": 2}], left=0, right=1)


def test_trendline_validates_ohlc_and_parameters():
    candles = [{"open": 10, "high": 11, "low": 9, "close": 10}] * 30
    candles[4] = {"open": 10, "high": 9, "low": 8, "close": 10}
    with pytest.raises(ValueError, match="Inconsistent OHLC"):
        run_trendline_break_retest(candles)
    good = [{"open": 10, "high": 11, "low": 9, "close": 10, "time": i} for i in range(30)]
    with pytest.raises(ValueError, match="nonnegative"):
        run_trendline_break_retest(good, min_stop_distance_pct=-0.1)


def test_no_pivot_lookahead_confirmation_is_stable():
    base = [
        {"open": 10, "high": 11, "low": low, "close": 10}
        for low in [8, 7, 5, 7, 8, 9, 8, 7]
    ]
    pivots_a = _pivot_lows(base, 2, 2)
    # Alter candles strictly after the confirmation index; earlier pivot must remain unchanged.
    changed = base + [{"open": 10, "high": 12, "low": 1, "close": 10}]
    pivots_b = _pivot_lows(changed, 2, 2)
    assert (2, 4) in pivots_a
    assert (2, 4) in pivots_b


def test_trendline_trade_gap_stop_uses_open_and_separates_costs():
    candles = [
        {"open": 110.0, "high": 112.0, "low": 108.0, "close": 110.0, "time": i}
        for i in range(30)
    ]
    # Two confirmed rising pivot lows: indices 3 and 8.
    candles[3].update({"low": 90.0})
    candles[8].update({"low": 95.0})
    # Third support touch, then close-break, then underside retest.
    candles[14].update({"low": 101.0, "close": 102.0})
    candles[16].update({"open": 103.0, "low": 101.5, "high": 104.0, "close": 102.0})
    candles[18].update({"open": 103.6, "high": 105.0, "low": 102.5, "close": 103.8})
    candles[19].update({"open": 103.5, "high": 103.9, "low": 103.0, "close": 103.4})
    # Adverse gap through the short stop.
    candles[20].update({"open": 106.0, "high": 107.0, "low": 105.0, "close": 106.0})

    result = run_trendline_break_retest(
        candles, fee_bps_per_side=5, slippage_bps_per_side=2,
        touch_tolerance_pct=0.20, max_retest_bars=48,
        max_holding_bars=10, pivot_left=2, pivot_right=2,
    )
    assert result["trade_count"] == 1
    trade = result["trades"][0]
    assert trade["exit_reason"] == "stop"
    assert trade["stop_gap"] is True
    assert trade["exit_reference_price"] == 106.0
    assert trade["exit_fill_price"] > 106.0
    assert trade["fee_r"] > 0
    assert trade["slippage_r"] > 0
    assert trade["net_r"] < trade["gross_r"]
    # Independently reconcile quote-price P&L, fees and R.
    filled_pnl_r = (trade["entry_fill_price"] - trade["exit_fill_price"]) / trade["initial_risk"]
    assert trade["net_r"] == pytest.approx(filled_pnl_r - trade["fee_r"], abs=1e-9)


def test_trendline_rejects_stop_at_reference_entry_even_if_slippage_creates_risk():
    candles = [
        {"open": 110.0, "high": 112.0, "low": 108.0, "close": 110.0, "time": i}
        for i in range(30)
    ]
    candles[3].update({"low": 90.0})
    candles[8].update({"low": 95.0})
    candles[14].update({"low": 101.0, "close": 102.0})
    candles[16].update({"open": 103.0, "low": 101.5, "high": 104.0, "close": 102.0})
    candles[18].update({"open": 103.6, "high": 105.0, "low": 102.5, "close": 103.8})
    # The next-open reference equals the stop; adverse short-entry slippage
    # would otherwise make stop - entry_fill appear slightly positive.
    candles[19].update({"open": 105.0, "high": 105.2, "low": 103.0, "close": 103.4})

    result = run_trendline_break_retest(
        candles, fee_bps_per_side=5, slippage_bps_per_side=2,
        touch_tolerance_pct=0.20, max_retest_bars=48,
        max_holding_bars=10, pivot_left=2, pivot_right=2,
    )
    assert result["trade_count"] == 0
    assert result["skipped_signals"]["invalid_risk"] == 1
