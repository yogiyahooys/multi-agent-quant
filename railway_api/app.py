from datetime import datetime, timezone
from fastapi import FastAPI

app = FastAPI(
    title="AI Trading Research Lab",
    version="0.1.0",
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
