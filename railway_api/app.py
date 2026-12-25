from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Query

from research.market_data import fetch_futures_klines

app = FastAPI(
    title="AI Trading Research Lab",
    version="0.2.0",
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
        return {
            "source": "Binance USD-M Futures public API",
            "symbol": symbol.upper(),
            "interval": interval,
            "count": len(rows),
            "candles": rows,
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Market data provider error: {type(exc).__name__}") from exc
