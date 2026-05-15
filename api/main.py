import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import redis

app = FastAPI(title="Geospatial Matching Demo")

r = redis.Redis(
    host=os.getenv("REDIS_HOST", "localhost"),
    port=int(os.getenv("REDIS_PORT", 6379)),
    decode_responses=True,
)

GEO_KEY = "riders"

AVAILABLE = "AVAILABLE"
MATCHING = "MATCHING"
BOOKED = "BOOKED"


def status_key(rider_id: str) -> str:
    return f"rider:{rider_id}:status"


def get_status(rider_id: str) -> str:
    return r.get(status_key(rider_id)) or AVAILABLE


class Rider(BaseModel):
    rider_id: str
    lat: float
    lon: float


class Position(BaseModel):
    lat: float
    lon: float


class MatchRequest(BaseModel):
    lat: float
    lon: float
    radius_km: float = 5.0


@app.post("/riders/register", status_code=201)
def register_rider(rider: Rider):
    r.geoadd(GEO_KEY, [rider.lon, rider.lat, rider.rider_id])
    r.set(status_key(rider.rider_id), AVAILABLE)
    return {"rider_id": rider.rider_id, "lat": rider.lat, "lon": rider.lon, "status": AVAILABLE}


@app.post("/match")
def match(req: MatchRequest):
    results = r.geosearch(
        GEO_KEY,
        longitude=req.lon,
        latitude=req.lat,
        radius=req.radius_km,
        unit="km",
        sort="ASC",
        withcoord=True,
        withdist=True,
    )
    if not results:
        return {"matched": None, "matches": []}

    available = [
        {"rider_id": r_id, "distance_km": round(float(dist), 4), "lon": coord[0], "lat": coord[1]}
        for r_id, dist, coord in results
        if get_status(r_id) == AVAILABLE
    ]

    if not available:
        return {"matched": None, "matches": []}

    top = available[0]
    r.set(status_key(top["rider_id"]), MATCHING)
    top["status"] = MATCHING

    for m in available[1:]:
        m["status"] = AVAILABLE

    return {"matched": top, "matches": available}


@app.patch("/riders/{rider_id}/position")
def update_position(rider_id: str, pos: Position):
    if not r.zscore(GEO_KEY, rider_id):
        raise HTTPException(status_code=404, detail="Rider not found")
    r.geoadd(GEO_KEY, [pos.lon, pos.lat, rider_id])
    return {"rider_id": rider_id, "lat": pos.lat, "lon": pos.lon}


@app.delete("/riders/{rider_id}", status_code=200)
def remove_rider(rider_id: str):
    removed = r.zrem(GEO_KEY, rider_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Rider not found")
    r.delete(status_key(rider_id))
    return {"rider_id": rider_id, "removed": True}


@app.get("/riders")
def list_riders():
    members = r.zrange(GEO_KEY, 0, -1)
    if not members:
        return {"riders": []}
    positions = r.geopos(GEO_KEY, *members)
    riders = [
        {"rider_id": m, "lon": pos[0], "lat": pos[1], "status": get_status(m)}
        for m, pos in zip(members, positions)
        if pos
    ]
    return {"riders": riders}
