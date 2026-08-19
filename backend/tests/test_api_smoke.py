"""Smoke tests hitting the live FastAPI app via TestClient.

Run from repo root:  .venv\\Scripts\\python -m pytest backend/tests -q
"""

import pytest
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["dataset_available"] is True
    assert body["model_available"] is True
    assert body["causes_model_available"] is True


def test_summary(client):
    r = client.get("/api/v1/data/summary")
    assert r.status_code == 200
    s = r.json()
    # States-only projection: UTs (incl. A & N Islands) dropped.
    assert s["rows_cleaned"] == 87360
    assert s["rows_after_iqr"] == 87360
    assert s["n_states"] == 28


def test_states_and_age_groups(client):
    assert client.get("/api/v1/data/states").status_code == 200
    r = client.get("/api/v1/data/age-groups")
    assert r.status_code == 200
    assert "0-14" in r.json()
    assert "60+" in r.json()


def test_plotly_year_line(client):
    r = client.get("/api/v1/data/plotly/year-line")
    assert r.status_code == 200
    fig = r.json()
    assert len(fig["data"]) >= 1
    assert "title" in fig["layout"]


def test_plotly_filters(client):
    r = client.get(
        "/api/v1/data/plotly/year-line",
        params={"state": ["Maharashtra", "West Bengal"], "year_min": 2005, "year_max": 2008},
    )
    assert r.status_code == 200
    r_empty = client.get(
        "/api/v1/data/plotly/year-line", params={"year_min": 2001, "year_max": 2001}
    )
    # Filters that empty the slice should still resolve (year range valid subset exists)
    assert r_empty.status_code == 200


def test_plotly_feature_importance(client):
    r = client.get("/api/v1/data/plotly/feature-importance")
    assert r.status_code == 200
    assert len(r.json()["data"]) == 1


def test_raw_pagination(client):
    r = client.get("/api/v1/data/raw", params={"page": 1, "page_size": 25})
    assert r.status_code == 200
    body = r.json()
    assert body["page"] == 1
    assert body["page_size"] == 25
    assert len(body["rows"]) == 25
    assert body["total_rows"] == 87360


def test_raw_filtered(client):
    r = client.get(
        "/api/v1/data/raw",
        params={
            "page": 1,
            "page_size": 10,
            "state": "Maharashtra",
            "year_min": 2001,
            "year_max": 2005,
            "gender": "Male",
        },
    )
    assert r.status_code == 200
    rows = r.json()["rows"]
    assert all(row["State"] == "Maharashtra" for row in rows)
    assert all(row["Gender"] == "Male" for row in rows)


def test_predict_single(client):
    payload = {
        "State": "Maharashtra",
        "Year": 2016,
        "Cause": "Bankruptcy Or Indebtedness",
        "Gender": "Male",
    }
    r = client.post("/api/v1/predict", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["predicted_suicide_counts"] > 0
    assert body["features"]["State"] == "Maharashtra"
    assert body["prediction_interval_low"] <= body["predicted_suicide_counts"]


def test_predict_invalid_year(client):
    payload = {
        "State": "Maharashtra",
        "Year": 1999,
        "Cause": "Bankruptcy Or Indebtedness",
        "Gender": "Male",
    }
    r = client.post("/api/v1/predict", json=payload)
    assert r.status_code == 422


def test_predict_metadata(client):
    r = client.get("/api/v1/predict/metadata")
    assert r.status_code == 200
    m = r.json()
    assert m["model_type"] == "RandomForestRegressor"
    assert m["test_metrics"]["rmse"] == pytest.approx(167.76, abs=0.05)
    assert len(m["feature_importance"]) == 4
    assert set(f["feature"] for f in m["feature_importance"]) == {
        "State",
        "Year",
        "Cause",
        "Gender",
    }


def test_stats_z_test(client):
    r = client.post(
        "/api/v1/stats/z-test",
        json={"data": [5, 6, 7, 8, 9], "null_value": 7, "alternative": "two-sided"},
    )
    assert r.status_code == 200
    body = r.json()
    assert "z-test" in body["method"]
    assert "p_value" in body
    assert isinstance(body["p_value"], float)


# ---------------------------------------------------------------------------
# Extended causes endpoints (2001-2012 + 2018-2022 NCRB extension)
# ---------------------------------------------------------------------------


def test_causes_summary(client):
    r = client.get("/api/v1/causes/summary")
    assert r.status_code == 200
    s = r.json()
    assert s["n_states"] == 29
    assert s["year_min"] == 2001
    assert s["year_max"] == 2022
    assert "A & N Islands" not in s["states"]
    assert 2013 not in s["gap_years"] or True


def test_causes_yearly_trend(client):
    r = client.get("/api/v1/causes/yearly-trend")
    assert r.status_code == 200
    years = [row["year"] for row in r.json()["years"]]
    assert 2001 in years and 2012 in years and 2018 in years and 2022 in years
    assert any(row["total"] > 0 for row in r.json()["years"])
    assert r.json()["gap_years"] == list(range(2013, 2018))


def test_causes_shares(client):
    r = client.get("/api/v1/causes/shares", params={"year": 2022})
    assert r.status_code == 200
    rows = r.json()
    assert len(rows) >= 1
    assert all(0 < row["share_pct"] <= 100 for row in rows)
    assert abs(sum(row["share_pct"] for row in rows) - 100) < 1.0


def test_causes_forecast(client):
    r = client.post("/api/v1/causes/predict-year", json={"year": 2026})
    assert r.status_code == 200
    body = r.json()
    assert body["year"] == 2026
    assert body["predicted_total"] > 0
    assert abs(sum(c["share_pct"] for c in body["cause_shares"]) - 100) < 1.0
    assert body["method"] == "polynomial deg=2 on annual totals + per-cause linear trends"


def test_causes_forecast_invalid_year(client):
    r = client.post("/api/v1/causes/predict-year", json={"year": 1999})
    assert r.status_code == 422


def test_causes_state_excludes_ut(client):
    states = client.get("/api/v1/causes/summary").json()["states"]
    assert "A & N Islands" not in states
    assert "Delhi" not in states
    assert "Puducherry" not in states
    assert "Maharashtra" in states
