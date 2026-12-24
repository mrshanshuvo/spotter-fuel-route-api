# Spotter Fuel Route API

Django + Django REST Framework API that takes a **start** and **finish** location inside the USA, computes the driving route using **1 single call** to the free OSRM routing API, finds the **cost-effective optimal fuel stops** along the route (500-mile max tank range, 10 MPG), and returns the full GeoJSON map geometry plus total fuel spend.

## Key Engineering Highlights
- **1 external routing API call per uncached route** via free OSRM (`router.project-osrm.org`). Repeat queries hit Django's cache (`routing_api_calls: 0`).
- **Zero runtime geocoding calls for the 8,151 truck stops:** `data/us_cities.csv` provides offline `(city, state) -> (lat, lon)` lookup, deduplicating by lowest price per `OPIS Truckstop ID`.
- **Fast spatial corridor pruning:** Downsamples the route polyline (~5-mile intervals) and buckets points into a coarse `0.5°` grid so coast-to-coast optimization runs in milliseconds.
- **Provably optimal O(n) fuel-stop solver:** At each reachable stop, buys only enough fuel to reach the first strictly cheaper stop within 500 miles; otherwise fills up completely to 500 miles and advances to the cheapest reachable stop ahead.
- **Automatic corridor widening:** Starts at 25 miles off-route and widens to 50/100 miles only if a sparse rural stretch lacks a station within 500 miles.

## Setup (Local)
```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python manage.py test routing
.\.venv\Scripts\python manage.py runserver
```

## Endpoints

### `GET /api/health/`
Returns service status and number of deduplicated US truck stops loaded.

### `POST /api/route/` (also supports `GET /api/route/?start=...&finish=...`)
Request body (JSON):
```json
{
  "start": "New York, NY",
  "finish": "Los Angeles, CA"
}
```
Response (abbreviated):
```json
{
  "start": { "query": "New York, NY", "latitude": 40.7128, "longitude": -74.006 },
  "finish": { "query": "Los Angeles, CA", "latitude": 34.0522, "longitude": -118.2437 },
  "total_distance_miles": 2789.4,
  "estimated_duration_minutes": 2498.2,
  "vehicle": { "max_range_miles": 500.0, "mpg": 10.0 },
  "total_gallons_needed": 278.94,
  "total_fuel_cost_usd": 841.12,
  "fuel_stops_count": 6,
  "corridor_radius_miles": 25.0,
  "routing_api_calls": 1,
  "fuel_stops": [
    {
      "opis_id": "...",
      "name": "...",
      "city": "...",
      "state": "...",
      "mile_marker": 442.1,
      "retail_price_per_gallon": 2.999,
      "gallons_purchased": 44.21,
      "cost_usd": 132.59
    }
  ],
  "route_geometry": { "type": "LineString", "coordinates": [[-74.0, 40.7], "..."] }
}
```

## 5-Minute Loom Walkthrough Outline
1. **0:00–1:30 — Postman Demo:** Call `GET /api/health/`, then `POST /api/route/` for `New York, NY` → `Los Angeles, CA` (note fast response, `routing_api_calls: 1`, `fuel_stops`, `total_fuel_cost_usd`, and GeoJSON `route_geometry`). Re-run to show caching (`routing_api_calls: 0`).
2. **1:30–2:30 — Second Route:** Show a short trip (`< 500 mi`, e.g., `New York, NY` → `Boston, MA` returning `fuel_stops_count: 0`).
3. **2:30–4:15 — Code Walkthrough:** Walk through `routing/services.py` (offline city lookup + O(1) dedup, single OSRM call, spatial grid corridor filter, greedy optimal refuel solver).
4. **4:15–5:00 — Tests & Wrap:** Show `manage.py test routing` passing cleanly.
