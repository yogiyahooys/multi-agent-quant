import pytest

from research.strategies.tl2_break_retest import (
    _anchor_values,
    run_tl2_break_retest,
)


def trendline_candles():
    candles = [
        {"open": 110.0, "high": 112.0, "low": 108.0, "close": 110.0, "time": i}
        for i in range(30)
    ]
    candles[3].update({"low": 90.0})
    candles[8].update({"low": 95.0})
    candles[14].update({"low": 101.0, "close": 102.0})
    candles[16].update({"open": 103.0, "low": 101.5, "high": 104.0, "close": 102.0})
    candles[17].update({"open": 104.0, "high": 104.5, "low": 103.0, "close": 103.5})
    candles[18].update({"open": 103.6, "high": 105.0, "low": 102.5, "close": 103.8})
    candles[19].update({"open": 103.5, "high": 103.9, "low": 103.0, "close": 103.4})
    candles[20].update({"open": 106.0, "high": 107.0, "low": 105.0, "close": 106.0})
    return candles


def test_tl2_uses_one_anchor_method_consistently():
    candle = {"open": 10.0, "high": 13.0, "low": 8.0, "close": 12.0}
    assert _anchor_values([candle], "wick") == [8.0]
    assert _anchor_values([candle], "body") == [10.0]


def test_tl2_break_retest_entry_next_open_and_stop_beyond_wick():
    result = run_tl2_break_retest(trendline_candles(), anchor_mode="wick")
    assert result["trade_count"] == 1
    trade = result["trades"][0]
    assert trade["break_index"] == 16
    assert trade["retest_index"] == 18
    assert trade["entry_index"] == 19
    assert trade["stop_price"] == pytest.approx(105.0105)
    assert trade["exit_reason"] == "stop"
    assert trade["stop_gap"] is True
    assert trade["exit_reference_price"] == 106.0


def test_tl2_failed_break_is_invalidated_before_later_retest():
    candles = trendline_candles()
    # Close back above the line immediately after the first break.
    candles[17].update({"open": 105.0, "high": 106.5, "low": 104.5, "close": 106.0})
    # Keep the line reclaimed through the next bar; the old retest is invalid.
    candles[18].update({"open": 105.0, "high": 105.5, "low": 104.8, "close": 105.5})
    candles[19].update({"open": 106.0, "high": 106.8, "low": 105.8, "close": 106.5})
    # A fresh close-break, then a later underside retest.
    candles[20].update({"open": 107.0, "high": 108.0, "low": 106.0, "close": 106.5})
    candles[21].update({"open": 107.5, "high": 107.5, "low": 107.0, "close": 107.5})
    candles[22].update({"open": 108.5, "high": 109.0, "low": 108.0, "close": 108.5})
    candles[23].update({"open": 108.5, "high": 109.0, "low": 108.0, "close": 108.5})
    result = run_tl2_break_retest(candles, anchor_mode="wick")
    assert result["trade_count"] == 1
    trade = result["trades"][0]
    assert trade["break_index"] == 20
    assert trade["retest_index"] == 22
    assert trade["entry_index"] == 23


def test_tl2_rejects_stop_at_or_below_reference_entry():
    candles = trendline_candles()
    candles[19].update({"open": 106.0, "high": 107.0, "low": 105.0, "close": 106.0})
    result = run_tl2_break_retest(candles, anchor_mode="wick")
    assert result["trade_count"] == 0
    assert result["skipped_signals"]["invalid_risk"] == 1


def test_tl2_validates_anchor_mode_and_stop_parameters():
    candles = trendline_candles()
    with pytest.raises(ValueError, match="anchor_mode"):
        run_tl2_break_retest(candles, anchor_mode="invalid")
    with pytest.raises(ValueError, match="finite and nonnegative"):
        run_tl2_break_retest(candles, stop_buffer_bps=-1)
