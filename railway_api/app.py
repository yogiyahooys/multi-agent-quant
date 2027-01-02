from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Query

from research.market_data import fetch_futures_klines, fetch_futures_history
from research.strategies.trendline_break_retest import run_trendline_break_retest

app = FastAPI(
    title="AI Trading Research Lab",
    version="0.3.0",
    description="Research and backtesting service. MT5 execution is intentionally not hosted here.",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "ai-trading-research-lab"}


@app.get("/api/v1/status")
def status() -> dict[str, str | bool]:
    return {
        "service": "AI Trading Research Lab",
        "status": "online",
        "mode": "research_only",
        "mt5_execution_enabled": False,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/v1/market/klines")
async def market_klines(
    symbol: str = Query(default="BTCUSDT", min_length=5, max_length=20),
    interval: str = Query(default="5m"),
    limit: int = Query(default=500, ge=10, le=1000),
) -> dict:
    try:
        rows = await fetch_futures_klines(symbol=symbol, interval=interval, limit=limit)
        return {"source": "Binance USD-M Futures public API", "symbol": symbol.upper(),
                "interval": interval, "count": len(rows), "candles": rows}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Market data provider error: {type(exc).__name__}") from exc


@app.get("/api/v1/research/trendline-break-retest")
async def trendline_backtest(
    symbol: str = Query(default="BTCUSDT", min_length=5, max_length=20),
    interval: str = Query(default="1h"),
    days: int = Query(default=365, ge=1, le=365),
    fee_bps_per_side: float = Query(default=5.0, ge=0, le=100),
    slippage_bps_per_side: float = Query(default=2.0, ge=0, le=100),
    min_stop_distance_pct: float = Query(default=0.0, ge=0, le=100),
    min_stop_distance_abs: float = Query(default=0.0, ge=0),
) -> dict:
    try:
        candles = await fetch_futures_history(symbol, interval, days, max_bars=20000)
        if len(candles) < 100:
            raise HTTPException(status_code=422, detail="Insufficient historical candles for this test")
        result = run_trendline_break_retest(
            candles,
            fee_bps_per_side=fee_bps_per_side,
            slippage_bps_per_side=slippage_bps_per_side,
            min_stop_distance_pct=min_stop_distance_pct,
            min_stop_distance_abs=min_stop_distance_abs,
        )
        result.update({
            "strategy": "TSG Trendline Break and Retest",
            "symbol": symbol.upper(),
            "interval": interval,
            "requested_days": days,
            "bars": len(candles),
            "first_candle_utc": datetime.fromtimestamp(candles[0]["time"] / 1000, timezone.utc).isoformat(),
            "last_candle_utc": datetime.fromtimestamp(candles[-1]["time"] / 1000, timezone.utc).isoformat(),
            "source": "Binance USD-M Futures public API",
            "validation_status": "research_only_not_oos_validated",
        })
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Research data provider error: {type(exc).__name__}") from exc
