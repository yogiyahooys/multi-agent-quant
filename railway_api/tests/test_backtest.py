import pytest

from research.backtest import run_backtest


def candle(op, hi, lo, cl, time=None):
    row = {"open": op, "high": hi, "low": lo, "close": cl}
    if time is not None:
        row["time"] = time
    return row


def test_enters_next_open_and_stops_conservatively_with_explicit_costs():
    candles = [
        candle(100, 101, 99, 100, 1),
        candle(100, 104, 97, 101, 2),
        candle(101, 103, 100, 102, 3),
    ]
    result = run_backtest(candles, [1, 0, 0], [2, 2, 2], [4, 4, 4], 0, 2, 10)
    trade = result["trades"][0]
    assert result["trade_count"] == 1
    assert trade["entry_index"] == 1
    assert trade["exit_reason"] == "stop"
    assert trade["exit_reference_price"] == 98
    assert trade["entry_fill_price"] > trade["entry_reference_price"]  # long buy pays up
    assert trade["net_r"] < -1
    assert result["slippage_r"] > 0
    assert trade["initial_risk"] == abs(trade["entry_fill_price"] - trade["stop_price"])
    assert trade["net_r"] == pytest.approx(trade["gross_r"] - trade["fee_r"] - trade["slippage_r"])


def test_short_stop_gap_fills_at_open_not_stop():
    candles = [
        candle(100, 101, 99, 100, 1),
        candle(100, 101, 99, 100, 2),
        candle(105, 106, 104, 105, 3),
    ]
    result = run_backtest(candles, [-1, 0, 0], [2, 2, 2], [5, 5, 5], 0, 2, 10)
    trade = result["trades"][0]
    assert trade["exit_reason"] == "stop"
    assert trade["stop_gap"] is True
    assert trade["exit_reference_price"] == 105
    assert result["stop_gap_count"] == 1
    assert trade["exit_fill_price"] > 105


def test_rejects_bad_ohlc_and_duplicate_timestamps():
    with pytest.raises(ValueError, match="Inconsistent OHLC"):
        run_backtest([candle(100, 99, 98, 100)], [0], [1], [2])
    with pytest.raises(ValueError, match="strictly increasing"):
        run_backtest([candle(100, 101, 99, 100, 1), candle(100, 101, 99, 100, 1)], [0, 0], [1, 1], [2, 2])


def test_invalid_risk_is_counted_not_silently_traded():
    candles = [candle(100, 101, 99, 100), candle(100, 101, 99, 100)]
    result = run_backtest(candles, [1, 0], [0, 1], [2, 2])
    assert result["trade_count"] == 0
    assert result["skipped_signals"]["invalid_distance_or_price"] == 1


def test_same_bar_stop_and_target_resolves_to_stop():
    candles = [candle(100, 101, 99, 100), candle(100, 105, 95, 100)]
    result = run_backtest(candles, [1, 0], [2, 2], [3, 3], 0, 0)
    assert result["trades"][0]["exit_reason"] == "stop"


def test_long_stop_gap_fills_at_open_not_stop():
    candles = [
        candle(100, 101, 99, 100, 1),
        candle(100, 101, 99, 100, 2),
        candle(95, 96, 94, 95, 3),
    ]
    result = run_backtest(candles, [1, 0, 0], [2, 2, 2], [5, 5, 5], 0, 2, 10)
    trade = result["trades"][0]
    assert trade["exit_reason"] == "stop"
    assert trade["stop_gap"] is True
    assert trade["exit_reference_price"] == 95
    assert trade["exit_fill_price"] < 95


def test_fractional_signal_and_unparseable_risk_are_counted_as_skipped():
    candles = [candle(100, 101, 99, 100), candle(100, 101, 99, 100)]
    result = run_backtest(candles, [1.5, 0], [2, 2], [3, 3])
    assert result["trade_count"] == 0
    assert result["skipped_signals"]["invalid_signal"] == 1

    result = run_backtest(candles, [1, 0], ["not-a-number", 2], [3, 3])
    assert result["trade_count"] == 0
    assert result["skipped_signals"]["invalid_distance_or_price"] == 1
