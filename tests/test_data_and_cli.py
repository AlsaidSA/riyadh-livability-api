import json

from riyadh_livability.cli import main
from riyadh_livability.data import load_areas, load_snapshot
from riyadh_livability.scoring import CATEGORIES


def test_bundled_areas_are_in_riyadh():
    areas = load_areas()
    assert len(areas) == 12
    for area in areas:
        assert 24.4 < area["lat"] < 25.0
        assert 46.4 < area["lon"] < 47.0
        assert area["osm_id"] > 0
        assert area["name_ar"]


def test_snapshot_covers_the_same_areas():
    snapshot = load_snapshot()
    assert [a["id"] for a in snapshot["areas"]] == [a["id"] for a in load_areas()]
    for area in snapshot["areas"]:
        assert set(area["counts"]) == set(CATEGORIES)
        assert all(isinstance(v, int) and v >= 0 for v in area["counts"].values())


def test_cli_rankings(capsys):
    assert main(["rankings"]) == 0
    out = capsys.readouterr().out
    assert "Al Olaya" in out
    assert "OpenStreetMap" in out


def test_cli_rankings_json_and_weights(capsys):
    assert main(["rankings", "--json", "--weights", "green=1,transit=0"]) == 0
    ranked = json.loads(capsys.readouterr().out)
    assert len(ranked) == 12
    assert ranked[0]["index"] >= ranked[-1]["index"]
