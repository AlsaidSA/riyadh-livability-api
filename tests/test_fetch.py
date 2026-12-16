import io
import json

import pytest

from riyadh_livability.fetch import (
    build_query,
    build_snapshot,
    classify,
    count_elements,
    fetch_counts,
    parse_count_elements,
)
from riyadh_livability.scoring import CATEGORIES


def test_classify():
    assert classify({"amenity": "school"}) == "education"
    assert classify({"amenity": "hospital"}) == "health"
    assert classify({"leisure": "park"}) == "green"
    assert classify({"highway": "bus_stop"}) == "transit"
    assert classify({"shop": "supermarket"}) == "food_retail"
    assert classify({"tourism": "museum"}) == "culture"
    assert classify({"amenity": "parking"}) is None
    assert classify({}) is None


def test_count_elements_deduplicates():
    elements = [
        {"type": "node", "id": 1, "tags": {"amenity": "cafe"}},
        {"type": "node", "id": 1, "tags": {"amenity": "cafe"}},  # duplicate
        {"type": "way", "id": 1, "tags": {"amenity": "cafe"}},  # different element
        {"type": "node", "id": 2, "tags": {"amenity": "parking"}},
    ]
    counts = count_elements(elements)
    assert counts["food_retail"] == 2
    assert sum(counts.values()) == 2


def test_build_query_covers_all_categories():
    query = build_query(24.69, 46.68, radius_m=1500)
    assert query.count("out count;") == len(CATEGORIES)
    assert "around:1500,24.69,46.68" in query
    assert '"amenity"~"^(college|kindergarten|school|university)$"' in query


def _count_payload(totals):
    return {
        "elements": [
            {"type": "count", "id": 0, "tags": {"total": str(total)}} for total in totals
        ]
    }


def test_parse_count_elements_fixture():
    counts = parse_count_elements(_count_payload([4, 12, 7, 55, 162, 2])["elements"])
    assert counts == {
        "education": 4,
        "health": 12,
        "green": 7,
        "transit": 55,
        "food_retail": 162,
        "culture": 2,
    }


def test_parse_count_elements_rejects_wrong_block_count():
    with pytest.raises(ValueError):
        parse_count_elements(_count_payload([1, 2])["elements"])


def test_fetch_counts_with_mocked_response():
    body = json.dumps(_count_payload([1, 2, 3, 4, 5, 6])).encode()

    def opener(request, timeout):
        assert b"data=" in request.data
        return io.BytesIO(body)

    assert fetch_counts(24.69, 46.68, opener=opener)["transit"] == 4


def test_fetch_counts_retries_then_raises():
    calls = []

    def opener(request, timeout):
        calls.append(1)
        raise OSError("boom")

    with pytest.raises(RuntimeError):
        fetch_counts(24.69, 46.68, opener=opener, retries=3, sleep=lambda s: None)
    assert len(calls) == 3


def test_build_snapshot_provenance():
    areas = [
        {"id": "x", "name_en": "X", "name_ar": "س", "lat": 24.7, "lon": 46.7,
         "osm_type": "node", "osm_id": 1}
    ]
    snapshot = build_snapshot(
        areas=areas,
        delay_s=0,
        fetcher=lambda lat, lon, radius: {name: 1 for name in CATEGORIES},
        today="2026-12-16",
    )
    assert snapshot["metadata"]["is_sample_data"] is False
    assert "ODbL" in snapshot["metadata"]["license"]
    assert snapshot["areas"][0]["counts"]["green"] == 1
