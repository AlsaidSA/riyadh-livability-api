"""Loading the bundled area definitions and POI-count snapshot."""

from __future__ import annotations

import json
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
AREAS_PATH = DATA_DIR / "areas.json"
SNAPSHOT_PATH = DATA_DIR / "snapshot.json"


def load_areas(path: Path | None = None) -> list[dict]:
    with open(path or AREAS_PATH, encoding="utf-8") as fh:
        return json.load(fh)["areas"]


def load_snapshot(path: Path | None = None) -> dict:
    with open(path or SNAPSHOT_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def snapshot_areas(snapshot: dict | None = None) -> list[dict]:
    """Areas from the snapshot, with their counts attached."""
    snapshot = snapshot if snapshot is not None else load_snapshot()
    return snapshot["areas"]
