# Agent Instruction
- this file is the masterplan for this project. follow the plan and check the plan if successful
- add useful commands to a makefile if exists. otherwise, create one
- all commands must be run locally within this folder. for example, if python, use venv. if java, use local mvnw

# Masterplan
Demo of geospatial matching using Redis — shows how to register geo-located entities and find the nearest one efficiently.

## Services (docker-compose)
- **redis** — Redis 7+ with no extra config needed; geospatial commands are built-in
- **api** — single Python (FastAPI) server, the only app in the demo

## API endpoints
- `POST /riders/register` — register a rider with `{ rider_id, lat, lon }`; stores into a Redis `GEOADD` key `riders`, sets status to `AVAILABLE`
- `POST /match` — given `{ lat, lon, radius_km }`, calls `GEOSEARCH` to find the nearest `AVAILABLE` rider, sets matched rider's status to `MATCHING`, returns ranked results with distances
- `PATCH /riders/{rider_id}/position` — update a rider's position `{ lat, lon }` using `GEOADD` (upsert)
- `DELETE /riders/{rider_id}` — remove a rider from the pool (`ZREM`)
- `GET /riders` — list all registered riders with their coordinates and current status

## Rider status
Stored in Redis as `rider:{rider_id}:status` (plain string key).
- `AVAILABLE` — default on register; eligible for matching
- `MATCHING` — set on the nearest rider when `POST /match` is called; excluded from future matches; position frozen
- `BOOKED` — final confirmed state; excluded from matches

## Key Redis commands demonstrated
- `GEOADD` — index a rider's position (also used as upsert for position updates)
- `GEOSEARCH` — find riders within radius, sorted by distance
- `GEOPOS` — retrieve stored coordinates
- `ZREM` — remove a member

## Scripts
- `simulate-driver.py` — registers 7 drivers, moves each ~200m every 5s, prints position/status table every 5s; drivers freeze once matched
- `order.py` — picks a random SF location, calls `POST /match`, prints matched driver and others in range
- `demo.py` — end-to-end demo: registers drivers, runs 3 match rounds with 8s gaps, shows status progression across rounds

## Stack
- Python 3.12, FastAPI, redis-py
- Docker Compose for local orchestration (api + redis)
- No auth, no persistence across restarts — pure demo

# Plan
- [x] Create `docker-compose.yml` with `redis` and `api` services
- [x] Create `api/` directory with `main.py` (FastAPI app skeleton)
- [x] Add `api/requirements.txt` (fastapi, uvicorn, redis-py)
- [x] Add `api/Dockerfile`
- [x] Implement `POST /riders/register` using `GEOADD`
- [x] Implement `POST /match` using `GEOSEARCH`
- [x] Implement `DELETE /riders/{rider_id}` using `ZREM`
- [x] Implement `GET /riders` using `GEOPOS`
- [x] Add `Makefile` with `up`, `down`, `logs`, `demo`, `simulate-driver`, `order` targets
- [x] Smoke test all endpoints with `curl` examples in `README.md`
- [x] Store rider status in Redis (`rider:{id}:status`), default `AVAILABLE` on register
- [x] Filter `GEOSEARCH` results to only `AVAILABLE` riders in `POST /match`
- [x] Set matched rider status to `MATCHING` on successful match
- [x] Expose status in `GET /riders` response
- [x] Add `PATCH /riders/{id}/position` for live position updates
- [x] `simulate-driver.py` — background threads move drivers every 5s, freeze on match
- [x] `order.py` — single-shot user order with randomised location
- [x] `demo.py` — multi-round match demo with interleaved driver movement
