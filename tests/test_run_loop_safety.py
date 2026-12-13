"""Safety behaviour of scripts/run_loop.py: dry run by default and risk-based sizing input."""
from __future__ import annotations

import importlib.util
import logging
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def run_loop():
    spec = importlib.util.spec_from_file_location("run_loop", REPO_ROOT / "scripts" / "run_loop.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def captured(run_loop, monkeypatch):
    calls = []

    def fake_execute_signal(signal, execution_cfg, mt5_cfg, positions=None):
        calls.append({"signal": signal, "cfg": execution_cfg})
        return {"status": "captured"}

    monkeypatch.setattr(run_loop, "execute_signal", fake_execute_signal)
    return calls


DECISION = {
    "decision": "EXECUTE",
    "order": {"symbol": "EURUSD", "action": "BUY", "volume": 5.0, "sl_price": 1.08, "tp_price": 1.10},
}


def _execute(run_loop, **kwargs):
    return run_loop.execute_trade(
        trading_decision=DECISION,
        config_dir=REPO_ROOT / "config",
        mt5_cfg={},
        positions=[],
        logger=logging.getLogger("test"),
        **kwargs,
    )


def test_dry_run_by_default(run_loop, captured):
    _execute(run_loop)
    assert captured[0]["cfg"]["dry_run"] is True


def test_live_flag_sends_orders(run_loop, captured):
    _execute(run_loop, live=True)
    assert captured[0]["cfg"]["dry_run"] is False


def test_default_config_sizes_by_risk(run_loop, captured):
    _execute(run_loop, risk_fraction=0.01)
    cfg, signal = captured[0]["cfg"], captured[0]["signal"]
    assert cfg["use_signal_volume"] is False
    assert cfg["use_risk_sizing"] is True
    assert signal["risk"]["risk_fraction_of_initial"] == 0.01
    assert signal["sl_price"] == 1.08


def test_skip_decision_never_executes(run_loop, captured):
    result = run_loop.execute_trade(
        trading_decision={"decision": "SKIP"},
        config_dir=REPO_ROOT / "config",
        mt5_cfg={},
        positions=[],
        logger=logging.getLogger("test"),
    )
    assert result["status"] == "NOT_EXECUTED"
    assert captured == []


@pytest.mark.parametrize(
    ("signal_risk", "per_trade", "expected"),
    [
        ({"risk_fraction_of_initial": 0.005}, 0.01, 0.005),  # throttled by guards -> keep
        ({"risk_fraction_of_initial": 0.5}, 0.01, 0.01),     # LLM asks for 50% -> capped
        ({}, 0.01, 0.01),                                     # missing -> per-trade budget
        ({"risk_fraction_of_initial": "bad"}, 0.01, 0.01),
        ({"risk_fraction_of_initial": 0.02}, None, 0.02),
    ],
)
def test_order_risk_fraction(run_loop, signal_risk, per_trade, expected):
    risk_cfg = {"trade_level": {"per_trade_risk": per_trade}}
    assert run_loop.order_risk_fraction({"risk": signal_risk}, risk_cfg) == expected


def test_shipped_risk_config_enforces_guards():
    import yaml

    risk_cfg = yaml.safe_load((REPO_ROOT / "config" / "risk_config.yaml").read_text())
    assert risk_cfg["enforcement"]["enabled"] is True
    assert risk_cfg["account_level"]["max_drawdown"] == 0.5



def test_scanner_keeps_hidden_symbols_and_broker_suffixes(run_loop, monkeypatch):
    monkeypatch.setattr(run_loop.mt5_connection, "initialize", lambda **kwargs: None)
    monkeypatch.setattr(run_loop.mt5_connection, "shutdown", lambda: None)
    monkeypatch.setattr(
        run_loop,
        "get_symbols",
        lambda: [
            {"name": "XAUUSDm", "visible": False, "trade_mode": 4, "spread": 900},
            {"name": "EURUSD.a", "visible": True, "trade_mode": 4, "spread": 999},
            {"name": "BTCUSD#", "visible": False, "trade_mode": 2, "spread": 500},
            {"name": "DISABLED", "visible": True, "trade_mode": 0, "spread": 1},
            {"name": "CLOSEONLY", "visible": True, "trade_mode": 3, "spread": 1},
        ],
    )

    selected = run_loop.scan_market_opportunities({}, logging.getLogger("scanner-test"))

    assert selected == ["BTCUSD#", "EURUSD.a", "XAUUSDm"]


def test_scanner_optional_allow_list_and_limit(run_loop, monkeypatch):
    monkeypatch.setattr(run_loop.mt5_connection, "initialize", lambda **kwargs: None)
    monkeypatch.setattr(run_loop.mt5_connection, "shutdown", lambda: None)
    monkeypatch.setattr(
        run_loop,
        "get_symbols",
        lambda: [
            {"name": "XAUUSDm", "trade_mode": 4},
            {"name": "EURUSD.a", "trade_mode": 4},
            {"name": "BTCUSD#", "trade_mode": 4},
        ],
    )

    selected = run_loop.scan_market_opportunities(
        {},
        logging.getLogger("scanner-test"),
        {"symbols": ["XAUUSDm", "BTCUSD#"], "symbol_limit": 1},
    )

    assert selected == ["BTCUSD#"]



def test_scanner_pre_screens_every_symbol_but_returns_only_candidates_and_positions(
    run_loop, monkeypatch
):
    monkeypatch.setattr(run_loop.mt5_connection, "initialize", lambda **kwargs: None)
    monkeypatch.setattr(run_loop.mt5_connection, "shutdown", lambda: None)
    monkeypatch.setattr(
        run_loop,
        "get_symbols",
        lambda: [
            {"name": "XAUUSDm", "trade_mode": 4},
            {"name": "EURUSD.a", "trade_mode": 4},
            {"name": "CLOSEONLY", "trade_mode": 3},
        ],
    )
    monkeypatch.setattr(
        run_loop,
        "get_open_positions",
        lambda: [{"symbol": "CLOSEONLY", "type": 1, "ticket": 123}],
    )
    scanned = []

    def fake_get_rates(symbol, timeframe, count, start_pos, ensure_select):
        scanned.append(symbol)
        return [{"symbol": symbol}]

    def fake_setup(rates, **kwargs):
        if rates[0]["symbol"] == "XAUUSDm":
            return {"status": "CONFIRMED", "action": "SELL"}
        return {"status": "NO_SETUP", "action": "HOLD"}

    monkeypatch.setattr(run_loop, "get_rates", fake_get_rates)
    monkeypatch.setattr(run_loop, "evaluate_bb_rsi2_setup", fake_setup)

    selected = run_loop.scan_market_opportunities(
        {},
        logging.getLogger("scanner-test"),
        strategy_cfg={"enabled": True, "rsi_period": 2},
    )

    assert scanned == ["EURUSD.a", "XAUUSDm"]
    assert selected == ["CLOSEONLY", "XAUUSDm"]
