from research.backtest import run_backtest


def test_enters_next_open_and_stops_conservatively():
    candles = [
        {"open": 100, "high": 101, "low": 99, "close": 100},
        {"open": 100, "high": 104, "low": 97, "close": 101},
        {"open": 101, "high": 103, "low": 100, "close": 102},
    ]
    result = run_backtest(candles, [1, 0, 0], [2, 2, 2], [4, 4, 4], 0, 0, 10)
    assert result["trade_count"] == 1
    assert result["trades"][0]["entry_index"] == 1
    assert result["trades"][0]["exit_reason"] == "stop"
    assert result["trades"][0]["net_r"] == -1


def test_no_trade_without_signal():
    candles = [{"open": 10, "high": 11, "low": 9, "close": 10}] * 3
    result = run_backtest(candles, [0, 0, 0], [1, 1, 1], [2, 2, 2])
    assert result["trade_count"] == 0
    assert result["net_r"] == 0
