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
