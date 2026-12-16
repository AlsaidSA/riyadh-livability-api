import pytest

from riyadh_livability.scoring import (
    CATEGORIES,
    category_score,
    rank_areas,
    score_area,
    validate_weights,
)


def test_category_score_linear_then_capped():
    assert category_score(0, 40) == 0
    assert category_score(20, 40) == 50
    assert category_score(40, 40) == 100
    assert category_score(400, 40) == 100  # cap: extra POIs add nothing


def test_category_score_rejects_bad_inputs():
    with pytest.raises(ValueError):
        category_score(-1, 40)
    with pytest.raises(ValueError):
        category_score(5, 0)


def test_weights_are_normalized():
    weights = validate_weights({"green": 2, "transit": 2})
    assert sum(weights.values()) == pytest.approx(1.0)
    assert weights["green"] > weights["education"]


def test_weight_validation():
    with pytest.raises(ValueError):
        validate_weights({"parks": 1})
    with pytest.raises(ValueError):
        validate_weights({"green": -1})
    with pytest.raises(ValueError):
        validate_weights({name: 0 for name in CATEGORIES})


def test_score_area_index_in_range_and_weighted():
    counts = {name: 0 for name in CATEGORIES}
    assert score_area(counts)["index"] == 0
    counts = {name: 10_000 for name in CATEGORIES}
    assert score_area(counts)["index"] == 100


def test_what_if_weights_change_the_answer():
    # Area A is all parks, area B is all transit.
    a = {"id": "a", "name_en": "A", "counts": {"green": 100}}
    b = {"id": "b", "name_en": "B", "counts": {"transit": 100}}
    green_first = rank_areas([a, b], weights={"green": 10, "transit": 0})
    assert green_first[0]["id"] == "a"
    transit_first = rank_areas([a, b], weights={"green": 0, "transit": 10})
    assert transit_first[0]["id"] == "b"


def test_ranking_order_and_tie_break():
    areas = [
        {"id": "low", "name_en": "Low", "counts": {}},
        {"id": "high", "name_en": "High", "counts": {name: 100 for name in CATEGORIES}},
        {"id": "mid-b", "name_en": "Mid B", "counts": {"green": 5}},
        {"id": "mid-a", "name_en": "Mid A", "counts": {"green": 5}},
    ]
    ranked = rank_areas(areas)
    assert [a["id"] for a in ranked] == ["high", "mid-a", "mid-b", "low"]
    assert [a["rank"] for a in ranked] == [1, 2, 3, 4]
