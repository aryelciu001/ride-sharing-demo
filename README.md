# Geospatial Matching Demo

Demonstrates Redis geospatial commands (`GEOADD`, `GEOSEARCH`, `GEOPOS`, `ZREM`) via a FastAPI service and three simulation scripts.

## Stack

- **FastAPI** — REST API
- **Redis 7** — geospatial index + rider status
- **Docker Compose** — orchestration

## Quick start

```bash
make up       # build and start api + redis
make down     # stop
make logs     # tail logs
```

## Simulate

Run these in separate terminals after `make up`.

### Driver simulator
Registers 7 drivers and moves each one ~200m every 5 seconds. Drivers freeze once matched.
```bash
make simulate-driver
```

### Place an order (user POV)
Picks a random location in SF and matches to the nearest available driver.
```bash
make order
```

### Full demo
Registers drivers, runs 3 match rounds with 8s gaps, shows status progression.
```bash
make demo
```

## API

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/riders/register` | Register a driver `{ rider_id, lat, lon }` → status `AVAILABLE` |
| `POST` | `/match` | Match nearest available driver `{ lat, lon, radius_km }` → sets status to `MATCHING` |
| `PATCH` | `/riders/{id}/position` | Update driver position `{ lat, lon }` |
| `GET` | `/riders` | List all drivers with position and status |
| `DELETE` | `/riders/{id}` | Remove a driver |

## Driver status

| Status | Meaning |
|--------|---------|
| `AVAILABLE` | Default on register; eligible for matching |
| `MATCHING` | Assigned to a user; excluded from future matches |
| `BOOKED` | Ride confirmed; excluded from future matches |
