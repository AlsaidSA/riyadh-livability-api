"""FastAPI service over the bundled snapshot. No live fetching at runtime."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query

from . import __version__
from .data import load_snapshot
from .scoring import (
    CATEGORIES,
    CATEGORY_LABELS,
    DEFAULT_CAPS,
    DEFAULT_WEIGHTS,
    rank_areas,
    score_area,
    validate_weights,
)

app = FastAPI(
    title="Riyadh Livability API",
    version=__version__,
    description=(
        "Transparent, radius-based livability scores for 12 areas of Riyadh, "
        "from OpenStreetMap POI counts. See /methodology for what this does "
        "and does not measure."
    ),
)

_snapshot = load_snapshot()


def _weights_from_params(params: dict) -> dict:
    overrides = {k: v for k, v in params.items() if v is not None}
    try:
        return validate_weights(overrides or None)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/health")
def health():
    return {
        "status": "ok",
        "areas": len(_snapshot["areas"]),
        "snapshot_generated_at": _snapshot["metadata"]["generated_at"],
    }


@app.get("/areas")
def areas():
    return {"areas": _snapshot["areas"], "metadata": _snapshot["metadata"]}


@app.get("/areas/{area_id}")
def area(area_id: str):
    for item in _snapshot["areas"]:
        if item["id"] == area_id:
            return {**item, **score_area(item["counts"])}
    raise HTTPException(status_code=404, detail=f"unknown area: {area_id}")


@app.get("/rankings")
def rankings(
    education_weight: float | None = Query(default=None, ge=0),
    health_weight: float | None = Query(default=None, ge=0),
    green_weight: float | None = Query(default=None, ge=0),
    transit_weight: float | None = Query(default=None, ge=0),
    food_retail_weight: float | None = Query(default=None, ge=0),
    culture_weight: float | None = Query(default=None, ge=0),
):
    """Rankings, with optional what-if weights.

    Pass any subset, for example /rankings?green_weight=0.4&transit_weight=0.4.
    Weights are normalized to sum to 1; categories you leave out keep their
    default weight before normalization.
    """
    weights = _weights_from_params(
        {
            "education": education_weight,
            "health": health_weight,
            "green": green_weight,
            "transit": transit_weight,
            "food_retail": food_retail_weight,
            "culture": culture_weight,
        }
    )
    return {
        "weights": weights,
        "caps": DEFAULT_CAPS,
        "snapshot_generated_at": _snapshot["metadata"]["generated_at"],
        "rankings": rank_areas(_snapshot["areas"], weights=weights),
    }


@app.get("/methodology")
def methodology():
    return {
        "summary": (
            "For each area I count OpenStreetMap POIs within "
            f"{_snapshot['metadata']['radius_m']} m of the area centre, convert each "
            "category count to a 0-100 score with a cap, and average the category "
            "scores with the weights below."
        ),
        "categories": {name: CATEGORY_LABELS[name] for name in CATEGORIES},
        "default_weights": DEFAULT_WEIGHTS,
        "caps": DEFAULT_CAPS,
        "category_score_formula": "100 * min(count, cap) / cap",
        "snapshot": _snapshot["metadata"],
        "limitations": [
            "Radius around an OSM place node, not official district boundaries.",
            "Counts reflect what is mapped in OpenStreetMap, which is incomplete "
            "and uneven across Riyadh. A low score can mean poor mapping, not "
            "poor services.",
            "Quantity only: a small clinic and a large hospital count the same.",
            "No data on rent, safety, traffic, school quality, or demographics.",
            "Caps and weights are my assumptions for v1, not official standards. "
            "Use the weight parameters on /rankings to test other priorities.",
        ],
    }
