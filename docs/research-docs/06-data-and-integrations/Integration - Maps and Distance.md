---
type: integration
status: locked
owner: AI
updated: 2026-12-06
tags: [integration]
---

# Integration - Maps and Distance

> **Status: locked (2026-12-06, wave 5 grilling sitting, [[Decision Log]]).** Owner decisions are recorded below; questions only a teammate or an outsider can answer were moved out under the lock rule in [[Conventions]] §4. Change it only through that section's change process.

## 1. Snapshot

- **Need:** Allocation distance ([[Research Report#7a. Requirements coverage (Prescribed mode)|R4]]); map views in the agent app and dashboards
- **Free primary option:** PostGIS straight-line (geodesic) distance on pin-code centroids
- **Fallback / upgrade:** self-hosted OSRM road distances
- **Catch:** No OSM tile caching for offline use; pin-code coordinates from the data.gov.in directory (GODL)
- **Evidence:** [[Research Report#^src-66|66]]–[[Research Report#^src-68|68]] · [[Sources#^src-190|190]]–[[Sources#^src-193|193]]
- **Used by:** [[R04 Allocation|R4]] · [[R06 Visit and Location Tracking|R6]] · [[R12 Dashboards|R12]]

## 2. What we need from it

- A distance between each agent's base and each case's location, to rank agents after the pin-code and DPD filters ([[Assumptions#AS1 Allocation basis|AS1]]).
- Coordinates for a case from its pin code (seed data has no geocoded addresses: [[Integration - Seed Data]]).
- Map tiles to show cases and visits in the web dashboard and agent app, with legal attribution.

## 3. Chosen provider and why

**Decided 2026-12-06:** PostGIS `geography` distance for v1, OSRM only if road distance is needed later.

- PostGIS is already in the stack ([[Decision Log]] 2026-12-04) and is available on Azure's managed PostgreSQL [[Sources#^src-184|184]].
- On `geography`, `ST_Distance` returns metres on the spheroid; `ST_DWithin` takes metres and uses a spatial index for its bounding-box check [[Sources#^src-191|191]]. The `<->` operator gives index-assisted nearest-neighbour ordering (on geography it uses the sphere) [[Sources#^src-191|191]].
- OSRM needs a second service and an extract to preprocess (Western Zone 213 MB, whole India 1.6 GB) [[Research Report#^src-67|67]]; its RAM need is not published in the README [[Sources#^src-192|192]], and the host may have only 4 GiB ([[Integration - Hosting]]).

## 4. Limits, quotas and cost

| Item | Value | Source |
|---|---|---|
| PostGIS | ₹0; part of our database | [[Sources#^src-184\|184]] |
| OSRM | ₹0; BSD-2-Clause; our CPU and RAM | [[Sources#^src-192\|192]] |
| Geofabrik India extracts (`.osm.pbf`) | Western 213 MB, Central 336 MB, Southern 535 MB, Northern 215 MB, Eastern 236 MB, North-Eastern 105 MB, all India 1.6 GB | [[Research Report#^src-67\|67]] |
| Public OSRM demo server | Limited to 1 request/s | [[Research Report#^src-68\|68]] |
| OSM standard tiles (`tile.openstreetmap.org`) | Light use only; may be blocked without notice; **no offline use, no bulk download or pre-seeding** | [[Research Report#^src-66\|66]] |

## 5. Account, keys and setup steps

_Steps only. Never put a key or password in the vault._

1. `CREATE EXTENSION postgis;` in the database [[Sources#^src-184|184]].
2. Store case and agent-base points as `geography(Point, 4326)` with a GiST index (column design belongs to the data model, wave 2).
3. Map tiles: use `https://tile.openstreetmap.org/{z}/{x}/{y}.png` exactly, send a User-Agent naming our app (library defaults like `python-requests` are blocked), let browsers send a Referer, honour cache headers [[Research Report#^src-66|66]].
4. Show "© OpenStreetMap contributors" linked to the copyright page, visible on the map [[Research Report#^src-66|66]][[Sources#^src-190|190]].
5. Only if OSRM is chosen: download the Geofabrik extract, then run `osrm-extract -p /opt/car.lua`, `osrm-partition`, `osrm-customize`, and `osrm-routed --algorithm mld` from the `ghcr.io/project-osrm/osrm-backend` image [[Sources#^src-192|192]].

## 6. Requests and responses we rely on

**PostGIS** [[Sources#^src-191|191]]:

- `ST_DWithin(geography, geography, distance_meters, use_spheroid = true)`: filter in `WHERE` (index-assisted).
- `ST_Distance(geography, geography)`: metres, for the ranking score (not index-assisted).
- `ORDER BY geog <-> <constant point> LIMIT n`: nearest-n; the index is used only in `ORDER BY` and only when one side is a constant.

**OSRM table service** (only if chosen) [[Sources#^src-193|193]]:

- `GET /table/v1/driving/{lon},{lat};{lon},{lat}…?sources=…&destinations=…&annotations=duration,distance`
- Response: `code` (`Ok`), `durations` (seconds, row-major, `null` if no route), `distances` (metres of the fastest route), `sources`, `destinations`. Errors: `NoTable`, HTTP 400.

## 7. Failure modes and fallback

| Failure | Handling |
|---|---|
| Pin code has no coordinates | Case cannot be ranked by distance; fall back to pin-code match only and flag it (the seed uses only pin codes with real coordinates) |
| Straight-line distance misleads (river, hills) | Known limit of v1; OSRM upgrade if the team decides |
| OSM tile server blocks us | Map shows no tiles; lists still work. No offline tiles by policy [[Research Report#^src-66\|66]] |
| OSRM out of memory on the host | Don't deploy it; stay on PostGIS |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- OSM data: ODbL; credit OpenStreetMap and say the data is under ODbL [[Sources#^src-190|190]]. Tiles: attribution visible on the map [[Research Report#^src-66|66]]. Covered by [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]].
- OSRM: BSD-2-Clause [[Sources#^src-192|192]]. PostGIS: open source (licence not re-checked).

## 9. Open questions

- [x] Pin-code coordinates: the data.gov.in "All India Pincode directory with latitude and longitude", Government Open Data License [[Sources#^src-220|220]][[Sources#^src-221|221]]. Placeholder coordinates exist and are dropped. A teammate downloads it in a browser (the page refuses scripts) and records the row count and missing rate: **team task** in [[Build Plan]] §3. The licence goes on the attribution list ([[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]]).
- [x] Distance: PostGIS straight-line for v1, OSRM later (decided 2026-12-06).
- [x] Agent location: home pin-code centroid ([[R04 Allocation|R4]]-BR4).
- [x] Offline map: none. The agent app shows the case address and an "Open in Maps" button that works when online; web dashboards use online OSM tiles with attribution (decided 2026-12-06).

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Research Report#^src-66|66]]–[[Research Report#^src-68|68]] · [[Sources#^src-184|184]] · [[Sources#^src-190|190]]–[[Sources#^src-193|193]]
