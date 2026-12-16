from fastapi.testclient import TestClient

from riyadh_livability.api import app
from riyadh_livability.data import load_snapshot
from riyadh_livability.scoring import CATEGORIES

client = TestClient(app)


def test_health():
    body = client.get("/health").json()
    assert body["status"] == "ok"
    assert body["areas"] == 12


def test_areas_match_snapshot():
    body = client.get("/areas").json()
    assert len(body["areas"]) == 12
    assert body["metadata"]["is_sample_data"] is False
    for area in body["areas"]:
        assert set(area["counts"]) == set(CATEGORIES)


def test_single_area_and_404():
    first = load_snapshot()["areas"][0]
    body = client.get(f"/areas/{first['id']}").json()
    assert body["name_en"] == first["name_en"]
    assert 0 <= body["index"] <= 100
    assert client.get("/areas/not-a-place").status_code == 404


def test_rankings_sorted_with_ranks():
    body = client.get("/rankings").json()
    indexes = [a["index"] for a in body["rankings"]]
    assert indexes == sorted(indexes, reverse=True)
    assert [a["rank"] for a in body["rankings"]] == list(range(1, 13))
    assert sum(body["weights"].values()) == 1.0


def test_rankings_weight_overrides():
    body = client.get("/rankings", params={"green_weight": 1, "transit_weight": 0}).json()
    assert body["weights"]["green"] > body["weights"]["education"]
    # Negative weights are rejected by query validation.
    assert client.get("/rankings", params={"green_weight": -1}).status_code == 422


def test_methodology_is_honest_about_limits():
    body = client.get("/methodology").json()
    assert body["category_score_formula"] == "100 * min(count, cap) / cap"
    assert any("not official district boundaries" in item for item in body["limitations"])
    assert "ODbL" in body["snapshot"]["license"]
