"""Command line: rebuild the snapshot, or print rankings from it."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .data import load_snapshot
from .fetch import DEFAULT_RADIUS_M, build_snapshot, write_snapshot
from .scoring import CATEGORIES, rank_areas


def _parse_weights(text: str | None) -> dict | None:
    if not text:
        return None
    weights = {}
    for part in text.split(","):
        name, _, value = part.partition("=")
        name = name.strip()
        if name not in CATEGORIES:
            raise SystemExit(f"unknown category: {name} (choose from {', '.join(CATEGORIES)})")
        try:
            weights[name] = float(value)
        except ValueError:
            raise SystemExit(f"weight for {name} is not a number: {value!r}") from None
    return weights


def cmd_fetch(args) -> int:
    print(f"Fetching POI counts from OpenStreetMap (radius {args.radius} m)...", file=sys.stderr)
    snapshot = build_snapshot(radius_m=args.radius, delay_s=args.delay)
    path = write_snapshot(snapshot, Path(args.output) if args.output else None)
    print(f"Wrote {path} ({len(snapshot['areas'])} areas, {snapshot['metadata']['generated_at']})")
    return 0


def cmd_rankings(args) -> int:
    snapshot = load_snapshot(Path(args.snapshot) if args.snapshot else None)
    weights = _parse_weights(args.weights)
    ranked = rank_areas(snapshot["areas"], weights=weights)
    if args.json:
        print(json.dumps(ranked, ensure_ascii=False, indent=2))
        return 0
    meta = snapshot["metadata"]
    print(f"Riyadh livability index — snapshot {meta['generated_at']}, radius {meta['radius_m']} m")
    print(f"Source: {meta['source']} ({meta['attribution']})")
    print()
    print(f"{'#':>2}  {'Area':<20} {'Index':>6}  " + "  ".join(f"{c:>11}" for c in CATEGORIES))
    for area in ranked:
        counts = "  ".join(f"{area['counts'][c]:>11}" for c in CATEGORIES)
        print(f"{area['rank']:>2}  {area['name_en']:<20} {area['index']:>6.2f}  {counts}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="riyadh-livability")
    sub = parser.add_subparsers(dest="command", required=True)

    fetch = sub.add_parser("fetch", help="rebuild the snapshot from OpenStreetMap")
    fetch.add_argument("--radius", type=int, default=DEFAULT_RADIUS_M)
    fetch.add_argument("--delay", type=float, default=3.0, help="seconds between areas")
    fetch.add_argument("--output", help="output path (default: bundled snapshot.json)")
    fetch.set_defaults(func=cmd_fetch)

    rankings = sub.add_parser("rankings", help="print rankings from the snapshot")
    rankings.add_argument("--weights", help="e.g. green=0.4,transit=0.4")
    rankings.add_argument("--snapshot", help="path to a snapshot JSON file")
    rankings.add_argument("--json", action="store_true")
    rankings.set_defaults(func=cmd_rankings)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
