---
type: integration
status: researching
owner: AI
updated: 2026-12-05
tags: [integration]
---

# Integration - Maps and Distance

> **Status: researching.** Wave 1 research of 2026-12-05 ([[Technical Research Plan]]). Facts below are sourced; anything marked **Proposal** waits for the owner. Not a specification until `locked`.

## 1. Snapshot

- **Need:** Allocation distance ([[Research Report#7a. Requirements coverage (Prescribed mode)|R4]]); map views in the agent app and dashboards
- **Free primary option:** PostGIS straight-line (geodesic) distance on pin-code centroids
- **Fallback / upgrade:** self-hosted OSRM road distances
- **Catch:** No OSM tile caching for offline use; pin-code coordinate source not yet verified
- **Evidence:** [[Research Report#^src-66|66]]–[[Research Report#^src-68|68]] · [[Sources#^src-190|190]]–[[Sources#^src-193|193]]
- **Used by:** [[R04 Allocation|R4]] · [[R06 Visit and Location Tracking|R6]] · [[R12 Dashboards|R12]]

## 2. What we need from it

- A distance between each agent's base and each case's location, to rank agents after the pin-code and DPD filters ([[Assumptions#AS1 Allocation basis|AS1]]).
- Coordinates for a case from its pin code (seed data has no geocoded addresses: [[Integration - Seed Data]]).
- Map tiles to show cases and visits in the web dashboard and agent app, with legal attribution.

## 3. Chosen provider and why

**Proposal (owner to confirm):** PostGIS `geography` distance for v1, OSRM only if road distance is needed later.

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
| Pin code has no coordinates | Case cannot be ranked by distance; fall back to pin-code match only and flag it (open question on data source) |
| Straight-line distance misleads (river, hills) | Known limit of v1; OSRM upgrade if the team decides |
| OSM tile server blocks us | Map shows no tiles; lists still work. No offline tiles by policy [[Research Report#^src-66\|66]] |
| OSRM out of memory on the host | Don't deploy it; stay on PostGIS |

## 8. Licence and permission

_The event's terms require permission for third-party APIs and datasets ([[Rules]], T&C 06)._

- OSM data: ODbL; credit OpenStreetMap and say the data is under ODbL [[Sources#^src-190|190]]. Tiles: attribution visible on the map [[Research Report#^src-66|66]]. Covered by [[Compliance Rules Register#CR-23 Hackathon originality, IP and third-party attribution|CR-23]].
- OSRM: BSD-2-Clause [[Sources#^src-192|192]]. PostGIS: open source (licence not re-checked).

## 9. Open questions

- [ ] **Pin-code coordinates:** which dataset, and its licence? The data.gov.in "All India Pincode Directory" page returned 403 on 2026-12-05; open it in a browser and record the fields, row count, licence and missing-coordinate rate.
- [ ] Owner: PostGIS straight-line for v1 and OSRM later (Proposal), or OSRM from the start?
- [ ] Agent location: base pin-code centroid, or last GPS fix from [[R06 Visit and Location Tracking|R6]]? Wave 2 design question for [[R04 Allocation|R4]]. Proposal in R04-BR4: home pin-code centroid.
- [ ] Does the agent app need a map at all offline? OSM policy forbids offline tiles; an offline map would need another tile source.

## Sources

- [[Research Report#5. Data and APIs|Research Report §5]]
- [[03 Data and APIs]]
- [[Research Report#^src-66|66]]–[[Research Report#^src-68|68]] · [[Sources#^src-184|184]] · [[Sources#^src-190|190]]–[[Sources#^src-193|193]]
