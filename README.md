# Riyadh Livability API

**Live demo:** https://alsaidsa.github.io/riyadh-livability-api/

I live and work in Riyadh, and "which district is good to live in?" is a
question people answer with opinions. I wanted a version I could inspect:
open data, a scoring formula I can read in one sitting, and weights I can
change to match what I actually care about. This project is that — a small
index of 12 areas of Riyadh, built only from OpenStreetMap data, with the
methodology and its limits written down next to the numbers.

It is not an official ranking and it does not measure everything that makes
a neighbourhood good. It measures one thing: how much mapped everyday
infrastructure — schools, health care, parks, public transport, food and
retail, culture — sits within 1.5 km of each area centre.

## What it does

- **A dated snapshot** (`riyadh_livability/data/snapshot.json`) of POI counts
  for 12 areas, fetched from OpenStreetMap through the Overpass API, with
  source, date, and licence recorded in the file. The API and demo run
  offline from this snapshot.
- **A transparent scoring model** (`riyadh_livability/scoring.py`): each
  category score is `100 * min(count, cap) / cap`, and the index is the
  weighted average of the six category scores. Caps stop one dense
  commercial strip from outweighing everything else.
- **What-if weights**: pass your own weights to the API, the CLI, or the
  demo sliders and the ranking recomputes. If you care about parks and
  transit and not about cafes, your ranking should say so.
- **A FastAPI service** (`/health`, `/areas`, `/areas/{id}`, `/rankings`,
  `/methodology`) and a **static browser demo** (`docs/index.html`) with no
  external dependencies — it works offline, map tiles included (there are
  none; the plot is plain coordinates).
- **A fetch pipeline** (`riyadh_livability/fetch.py`) so anyone can rebuild
  the snapshot from source and check my counts.

## Current ranking

Snapshot of 2026-12-16, default weights, counts within 1.5 km of each centre:

| # | Area | Index | Education | Health | Parks | Transit | Food & retail | Culture |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Al Olaya (العليا) | 70.4 | 4 | 12 | 7 | 55 | 162 | 2 |
| 2 | Ad Dirah (الديرة) | 52.8 | 2 | 1 | 11 | 69 | 29 | 5 |
| 3 | Al Malaz (الملز) | 50.1 | 5 | 8 | 6 | 43 | 16 | 2 |
| 4 | As Suwaidi (السويدي) | 47.4 | 17 | 1 | 5 | 39 | 15 | 1 |
| 5 | Al Muruj (المروج) | 39.6 | 6 | 2 | 6 | 26 | 60 | 0 |
| 6 | Al Yasmin (الياسمين) | 37.4 | 2 | 8 | 6 | 18 | 58 | 0 |
| 7 | Al Badi'ah (البديعة) | 31.3 | 2 | 2 | 8 | 31 | 6 | 1 |
| 8 | An Naseem East (النسيم الشرقي) | 25.0 | 10 | 3 | 3 | 0 | 4 | 0 |
| 9 | Al Andalus (الأندلس) | 15.2 | 1 | 1 | 7 | 5 | 10 | 0 |
| 10 | An Narjis (النرجس) | 14.6 | 2 | 2 | 3 | 6 | 16 | 0 |
| 11 | Qurtubah (قرطبة) | 11.8 | 2 | 0 | 3 | 8 | 10 | 0 |
| 12 | Ash Shifa (الشفا) | 8.1 | 2 | 0 | 3 | 0 | 7 | 0 |

Treat the order as "most mapped infrastructure nearby", not "best place to
live". See Limitations.

## Methodology

**Areas.** Twelve well-known areas spread across the city: Al Olaya, Al
Malaz, Ad Dirah, Al Muruj, An Narjis, Al Yasmin, Qurtubah, An Naseem East,
Al Andalus, Ash Shifa, As Suwaidi, and Al Badi'ah. Each centre is the
OpenStreetMap place node for that area (node ids and Arabic names are in
`riyadh_livability/data/areas.json`). I count POIs within a 1.5 km radius of
the centre. That is a proxy: the circles overlap, and they are not official
district boundaries.

**Categories and OSM tags.**

| Category | Weight | Cap | OpenStreetMap tags |
| --- | ---: | ---: | --- |
| Education | 20% | 12 | `amenity=school/university/college/kindergarten` |
| Health | 20% | 15 | `amenity=hospital/clinic/doctors/dentist` |
| Parks and green space | 15% | 12 | `leisure=park/garden/playground` |
| Public transport | 20% | 50 | `public_transport=station/stop_position/platform`, `highway=bus_stop`, `railway=station/subway_entrance/tram_stop` |
| Food and retail | 15% | 100 | `amenity=cafe/restaurant/fast_food/food_court/marketplace`, `shop=supermarket/convenience/mall/department_store/bakery/greengrocer` |
| Culture | 10% | 5 | `amenity=library/theatre/cinema/arts_centre`, `tourism=museum/gallery` |

**Scoring.** Category score = `100 * min(count, cap) / cap`. The cap is the
count at which I stop giving extra credit. Index = weighted average of the
category scores, so it stays in 0–100. The weights are my assumptions for v1, and the caps are calibrated to the
counts actually mapped in the first snapshot — residential areas have far
fewer mapped POIs than I first guessed. Neither is an official standard — the whole point of exposing
them is that you can disagree productively.

## Data sources and licences

- **POI counts and area centres**: OpenStreetMap, fetched via the Overpass
  API on 2026-12-16. © OpenStreetMap contributors, available under the
  [Open Database License (ODbL)](https://www.openstreetmap.org/copyright).
  The snapshot in this repo is a derived database under that licence; the
  attribution above must stay with it.
- **Code**: MIT (see `LICENSE`). The MIT licence covers my code, not the
  OpenStreetMap data.

This is real fetched data, not sample data — `is_sample_data` is `false` in
the snapshot metadata, and the fetch command below reproduces it (counts
will drift as OpenStreetMap changes).

## Quickstart

You need Python 3.11 or newer.

```bash
git clone https://github.com/AlsaidSA/riyadh-livability-api.git
cd riyadh-livability-api
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

Run the tests and print the ranking:

```bash
python -m pytest -q
python -m riyadh_livability.cli rankings
python -m riyadh_livability.cli rankings --weights green=0.4,transit=0.4
```

Start the API:

```bash
uvicorn riyadh_livability.api:app --reload
```

Then open http://127.0.0.1:8000/docs, or use the examples below.

### Docker

```bash
docker build -t riyadh-livability-api .
docker run --rm -p 8000:8000 riyadh-livability-api
curl http://127.0.0.1:8000/health
```

### Browser demo

Open `docs/index.html` in a browser, or serve the folder:

```bash
python -m http.server --directory docs 8080
```

The demo embeds the same snapshot and runs the same scoring in JavaScript,
so the ranking matches the Python package. Once GitHub Pages is enabled for
the repo, the workflow in `.github/workflows/pages.yml` publishes it.

### Refreshing the data

```bash
python -m riyadh_livability.cli fetch
```

This re-queries Overpass for all 12 areas (it takes a few minutes; the
shared Overpass instances are slow and occasionally return 502, so the
fetcher retries across instances) and rewrites the snapshot with a new date.

## API examples

```bash
curl http://127.0.0.1:8000/health
# {"status":"ok","areas":12,"snapshot_generated_at":"2026-12-16"}

curl http://127.0.0.1:8000/areas/al-olaya
curl http://127.0.0.1:8000/rankings
curl "http://127.0.0.1:8000/rankings?green_weight=0.4&transit_weight=0.4"
curl http://127.0.0.1:8000/methodology
```

Weights are normalized to sum to 1; categories you leave out keep their
default weight before normalization.

## Limitations

- **Radius, not boundaries.** Circles around place nodes overlap and do not
  match official districts. Two nearby areas share many of the same POIs.
- **Mapping completeness.** Counts reflect what is mapped in OpenStreetMap,
  which is incomplete and uneven across Riyadh. A low score can mean poor
  mapping, not poor services. This is the biggest caveat in the project.
- **Quantity only.** A small clinic and a large hospital count the same; a
  pocket park and a large park count the same. No quality, size, or
  capacity data.
- **Missing factors.** No rent, safety, traffic, school quality,
  demographics, or walkability. Livability is bigger than POI counts.
- **My assumptions.** Caps, weights, radius, and tag choices are mine.
  Change them and the ranking moves — that sensitivity is a feature, but it
  means the default ranking is one opinion with receipts, not a fact.

## Roadmap

- Real district boundaries if suitably licensed open data exists, with the
  radius method kept as a fallback.
- A second data source to cross-check OpenStreetMap completeness per
  category.
- Distance-weighted scoring (a school 100 m away should count more than
  one 1.4 km away), compared against the plain count method.
- Sensitivity analysis: how stable is the ranking when caps and weights
  move across plausible ranges?
- A scheduled snapshot refresh that opens a pull request with a diff when
  counts change.

## About

I'm Abdullah Alsaid, an AI and machine learning engineer in Riyadh. More of
my work is at [alsaid.me](https://alsaid.me).
