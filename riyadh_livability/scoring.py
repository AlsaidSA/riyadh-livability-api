"""Scoring model.

Each category score is linear in the POI count up to a cap, then flat:

    category_score = 100 * min(count, cap) / cap

The cap is the count at which I stop giving extra credit. Without a cap, one
dense commercial strip could outweigh everything else. The overall index is
the weighted average of the category scores, so it always stays in 0-100.
Weights are normalized, so callers can pass any non-negative numbers that
sum to more than zero (for example percentages).
"""

from __future__ import annotations

CATEGORIES = ("education", "health", "green", "transit", "food_retail", "culture")

CATEGORY_LABELS = {
    "education": "Education",
    "health": "Health",
    "green": "Parks and green space",
    "transit": "Public transport",
    "food_retail": "Food and retail",
    "culture": "Culture",
}

# Counts (within the snapshot radius) at which a category reaches 100.
# These are my v1 assumptions, not official standards. See README.
# Calibrated against the counts actually mapped in OpenStreetMap in the
# first snapshot (2026-12-16): residential areas have far fewer mapped POIs
# than a naive guess suggests, and caps far above the mapped range would
# squash every score towards zero.
DEFAULT_CAPS = {
    "education": 12,
    "health": 15,
    "green": 12,
    "transit": 50,
    "food_retail": 100,
    "culture": 5,
}

DEFAULT_WEIGHTS = {
    "education": 0.20,
    "health": 0.20,
    "green": 0.15,
    "transit": 0.20,
    "food_retail": 0.15,
    "culture": 0.10,
}


def validate_weights(weights: dict | None) -> dict:
    """Return a complete, normalized weight dict or raise ValueError."""
    if weights is None:
        weights = dict(DEFAULT_WEIGHTS)
    else:
        unknown = set(weights) - set(CATEGORIES)
        if unknown:
            raise ValueError(f"unknown categories: {', '.join(sorted(unknown))}")
        merged = dict(DEFAULT_WEIGHTS)
        merged.update(weights)
        weights = merged
    for name, value in weights.items():
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError(f"weight for {name} must be a number")
        if value < 0:
            raise ValueError(f"weight for {name} must not be negative")
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("at least one weight must be greater than zero")
    return {name: value / total for name, value in weights.items()}


def validate_caps(caps: dict | None) -> dict:
    if caps is None:
        return dict(DEFAULT_CAPS)
    unknown = set(caps) - set(CATEGORIES)
    if unknown:
        raise ValueError(f"unknown categories: {', '.join(sorted(unknown))}")
    merged = dict(DEFAULT_CAPS)
    merged.update(caps)
    for name, value in merged.items():
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
            raise ValueError(f"cap for {name} must be greater than zero")
    return merged


def category_score(count: int, cap: float) -> float:
    if count < 0:
        raise ValueError("count must not be negative")
    if cap <= 0:
        raise ValueError("cap must be greater than zero")
    return round(100.0 * min(count, cap) / cap, 2)


def score_area(counts: dict, weights: dict | None = None, caps: dict | None = None) -> dict:
    """Score one area from its category counts."""
    weights = validate_weights(weights)
    caps = validate_caps(caps)
    unknown = set(counts) - set(CATEGORIES)
    if unknown:
        raise ValueError(f"unknown categories: {', '.join(sorted(unknown))}")
    scores = {
        name: category_score(int(counts.get(name, 0)), caps[name]) for name in CATEGORIES
    }
    index = round(sum(scores[name] * weights[name] for name in CATEGORIES), 2)
    return {"category_scores": scores, "index": index, "weights": weights, "caps": caps}


def rank_areas(areas: list[dict], weights: dict | None = None, caps: dict | None = None) -> list[dict]:
    """Return areas with scores added, best first. Ties break by name."""
    ranked = []
    for area in areas:
        result = score_area(area.get("counts", {}), weights=weights, caps=caps)
        ranked.append({**area, **result})
    ranked.sort(key=lambda a: (-a["index"], a["name_en"]))
    for position, area in enumerate(ranked, start=1):
        area["rank"] = position
    return ranked
