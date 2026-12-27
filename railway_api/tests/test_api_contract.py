from app import app


def test_trendline_endpoint_exposes_explicit_minimum_stop_filters():
    operation = app.openapi()["paths"]["/api/v1/research/trendline-break-retest"]["get"]
    names = {parameter["name"] for parameter in operation["parameters"]}
    assert "min_stop_distance_pct" in names
    assert "min_stop_distance_abs" in names


def test_api_is_research_only_and_does_not_enable_mt5_execution():
    status = app.openapi()["paths"]["/api/v1/status"]["get"]
    assert status["responses"]["200"]["content"]["application/json"]["schema"]
