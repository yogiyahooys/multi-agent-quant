from app import app, status


def test_trendline_endpoint_exposes_explicit_minimum_stop_filters():
    operation = app.openapi()["paths"]["/api/v1/research/trendline-break-retest"]["get"]
    names = {parameter["name"] for parameter in operation["parameters"]}
    assert "min_stop_distance_pct" in names
    assert "min_stop_distance_abs" in names


def test_api_is_research_only_and_does_not_enable_mt5_execution():
    result = status()
    assert result["mode"] == "research_only"
    assert result["mt5_execution_enabled"] is False
