import pytest
from fastapi.testclient import TestClient

from api import app

client = TestClient(app)


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_scenarios():
    response = client.get("/api/v1/scenarios")

    assert response.status_code == 200
    assert response.json()["scenarios"] == [100, 75, 50, 25, 10]


def test_overview():
    response = client.get("/api/v1/scenarios/50/overview")

    assert response.status_code == 200

    data = response.json()

    assert data["scenario"] == "50%"
    assert data["alerts_processed"] == 4457
    assert data["human_reviews"] == 2026
    assert data["ai_decisions"] == 2431
    assert data["decision_cost"] == pytest.approx(172.078)


@pytest.mark.parametrize(
    "capacity",
    ["10", "25", "50", "75", "100"],
)
def test_overview_consistency(capacity):
    response = client.get(f"/api/v1/scenarios/{capacity}/overview")

    assert response.status_code == 200

    data = response.json()

    assert data["human_reviews"] + data["ai_decisions"] == data["alerts_processed"]

    assert data["human_review_rate"] == pytest.approx(
        data["human_reviews"] / data["alerts_processed"]
    )


def test_invalid_capacity():
    response = client.get("/api/v1/scenarios/99/overview")

    assert response.status_code == 422


def test_unknown_endpoint():
    response = client.get("/unknown")

    assert response.status_code == 404


@pytest.mark.parametrize(
    "capacity",
    ["10", "25", "50", "75", "100"],
)
def test_analyst_workload(capacity):
    response = client.get(f"/api/v1/scenarios/{capacity}/analysts")

    assert response.status_code == 200

    analysts = response.json()

    overview = client.get(f"/api/v1/scenarios/{capacity}/overview").json()

    assert len(analysts) == 10

    assert (
        sum(analyst["assigned_alerts"] for analyst in analysts)
        == overview["human_reviews"]
    )

    for analyst in analysts:
        assert analyst["assigned_alerts"] <= analyst["capacity"]

        assert 0 <= analyst["utilisation"] <= 1

        assert analyst["frauds_detected"] <= analyst["fraud_cases"]


def test_strategy_comparison():
    response = client.get("/api/v1/strategies")

    assert response.status_code == 200

    data = response.json()

    assert len(data["strategies"]) == 5

    assert data["best_strategy"] == "Smart Analyst Routing"

    assert data["best_average_cost"] == pytest.approx(0.032469149652232444)


def test_capacity_comparison():
    response = client.get("/api/v1/capacity")

    assert response.status_code == 200

    data = response.json()

    assert [row["scenario"] for row in data] == [
        "AI Only",
        "10%",
        "25%",
        "50%",
        "75%",
        "100%",
    ]

    costs = [row["average_cost"] for row in data]

    assert costs == sorted(costs, reverse=True)


def test_invalid_analyst_capacity():
    response = client.get("/api/v1/scenarios/99/analysts")

    assert response.status_code == 422
