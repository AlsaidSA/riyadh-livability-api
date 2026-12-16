"""Fetch POI counts from OpenStreetMap via the Overpass API.

For each area centre, one Overpass query returns every mapped point of
interest within the radius that matches one of my six categories. I count
them locally, de-duplicated by OSM element, and store only the counts plus
full provenance (source, query shape, date, licence) in the snapshot.

OpenStreetMap data is available under the Open Database License (ODbL):
https://www.openstreetmap.org/copyright
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from datetime import date, timezone, datetime
from pathlib import Path

from .data import SNAPSHOT_PATH, load_areas
from .scoring import CATEGORIES

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
# The main instance is shared and returns 502/429 under load, so retries
# rotate through its sibling instances.
OVERPASS_URLS = [
    OVERPASS_URL,
    "https://lz4.overpass-api.de/api/interpreter",
    "https://z.overpass-api.de/api/interpreter",
]
USER_AGENT = "riyadh-livability-api/0.1 (https://github.com/AlsaidSA/riyadh-livability-api)"
DEFAULT_RADIUS_M = 1500

# How OSM tags map to my categories. An element counts once, in the first
# category it matches, in this order.
CATEGORY_TAGS = {
    "education": {"amenity": {"school", "university", "college", "kindergarten"}},
    "health": {"amenity": {"hospital", "clinic", "doctors", "dentist"}},
    "green": {"leisure": {"park", "garden", "playground"}},
    "transit": {
        "public_transport": {"station", "stop_position", "platform"},
        "highway": {"bus_stop"},
        "railway": {"station", "subway_entrance", "tram_stop"},
    },
    "food_retail": {
        "amenity": {"cafe", "restaurant", "fast_food", "food_court", "marketplace"},
        "shop": {"supermarket", "convenience", "mall", "department_store", "bakery", "greengrocer"},
    },
    "culture": {
        "amenity": {"library", "theatre", "cinema", "arts_centre"},
        "tourism": {"museum", "gallery"},
    },
}


def classify(tags: dict) -> str | None:
    for category in CATEGORIES:
        for key, values in CATEGORY_TAGS[category].items():
            if tags.get(key) in values:
                return category
    return None


def count_elements(elements: list[dict]) -> dict:
    """Count classified POIs from element-level data, de-duplicated by id.

    The snapshot fetch uses Overpass count blocks, but this is handy for
    checking a downloaded extract against the same tag mapping.
    """
    counts = {name: 0 for name in CATEGORIES}
    seen = set()
    for element in elements:
        key = (element.get("type"), element.get("id"))
        if key in seen:
            continue
        seen.add(key)
        category = classify(element.get("tags") or {})
        if category:
            counts[category] += 1
    return counts


def build_query(lat: float, lon: float, radius_m: int = DEFAULT_RADIUS_M) -> str:
    """One Overpass QL request with one `out count` block per category.

    Count blocks keep the response tiny and avoid downloading geometry I do
    not need. Elements matching two clauses inside one category are counted
    once (Overpass unions de-duplicate); an element matching two different
    categories would count in both, which is rare with these tag sets.
    """
    parts = ["[out:json][timeout:90];"]
    for category in CATEGORIES:
        clauses = []
        for key, values in CATEGORY_TAGS[category].items():
            pattern = "^(" + "|".join(sorted(values)) + ")$"
            clauses.append(f'nwr["{key}"~"{pattern}"](around:{radius_m},{lat},{lon});')
        parts.append("(" + " ".join(clauses) + ");out count;")
    return "\n".join(parts)


def parse_count_elements(elements: list[dict]) -> dict:
    """Map the ordered count blocks in an Overpass response to categories."""
    counts = [e for e in elements if e.get("type") == "count"]
    if len(counts) != len(CATEGORIES):
        raise ValueError(f"expected {len(CATEGORIES)} count blocks, got {len(counts)}")
    return {
        category: int(element["tags"]["total"])
        for category, element in zip(CATEGORIES, counts)
    }


def fetch_counts(
    lat: float,
    lon: float,
    radius_m: int = DEFAULT_RADIUS_M,
    opener=None,
    retries: int = 3,
    sleep=time.sleep,
) -> dict:
    query = build_query(lat, lon, radius_m)
    open_fn = opener or urllib.request.urlopen
    last_error = None
    for attempt in range(retries):
        request = urllib.request.Request(
            OVERPASS_URLS[attempt % len(OVERPASS_URLS)],
            data=urllib.parse.urlencode({"data": query}).encode(),
            headers={"User-Agent": USER_AGENT},
        )
        try:
            with open_fn(request, timeout=120) as response:
                payload = json.load(response)
            return parse_count_elements(payload.get("elements", []))
        except Exception as exc:  # Overpass is a shared service; 502/429 happen
            last_error = exc
            if attempt + 1 < retries:
                sleep(5 * (attempt + 1))
    raise RuntimeError(f"Overpass fetch failed after {retries} attempts: {last_error}")


def build_snapshot(
    areas: list[dict] | None = None,
    radius_m: int = DEFAULT_RADIUS_M,
    delay_s: float = 2.0,
    fetcher=fetch_counts,
    today: str | None = None,
    on_area=None,
) -> dict:
    areas = areas if areas is not None else load_areas()
    snapshot_areas = []
    for i, area in enumerate(areas):
        if i and delay_s:
            time.sleep(delay_s)  # be polite to the shared Overpass instance
        counts = fetcher(area["lat"], area["lon"], radius_m)
        snapshot_areas.append({**area, "counts": counts})
        if on_area:
            on_area(area, counts)
    return {
        "metadata": {
            "generated_at": today or datetime.now(timezone.utc).date().isoformat(),
            "source": "OpenStreetMap via the Overpass API (https://overpass-api.de)",
            "license": "ODbL 1.0 — © OpenStreetMap contributors, https://www.openstreetmap.org/copyright",
            "attribution": "© OpenStreetMap contributors",
            "radius_m": radius_m,
            "method": (
                "For each area, POIs mapped in OpenStreetMap within the radius of the "
                "area centre (an OSM place node) were counted by category. This is a "
                "radius-based proxy, not official district boundaries. Counts reflect "
                "what is mapped in OSM, which is incomplete and uneven across the city."
            ),
            "query": "Overpass QL built by riyadh_livability.fetch.build_query; "
            "tag mapping in CATEGORY_TAGS in the same module.",
            "area_centres": "OSM place nodes listed in riyadh_livability/data/areas.json",
            "is_sample_data": False,
        },
        "areas": snapshot_areas,
    }


def write_snapshot(snapshot: dict, path: Path | None = None) -> Path:
    path = path or SNAPSHOT_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(snapshot, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return path
