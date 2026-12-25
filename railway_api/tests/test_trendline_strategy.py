from research.strategies.trendline_break_retest import _pivot_lows


def test_pivot_is_only_confirmed_after_right_side_bars():
    candles = [
        {"low": 5}, {"low": 4}, {"low": 2}, {"low": 4}, {"low": 5},
        {"low": 6}, {"low": 5},
    ]
    pivots = _pivot_lows(candles, left=2, right=2)
    assert (2, 4) in pivots
