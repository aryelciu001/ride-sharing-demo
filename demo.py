#!/usr/bin/env python3
import random
import threading
import time
import requests

BASE = "http://localhost:8000"

LAT_RANGE = (37.74, 37.81)
LON_RANGE = (-122.45, -122.38)
MOVE_DELTA = 0.002       # ~200 m per tick
MOVE_INTERVAL = 5        # seconds between position updates
ROUND_INTERVAL = 8       # seconds between match rounds — ensures at least one move fires

RIDERS = [
    {"rider_id": "alice",  "lat": 37.7749, "lon": -122.4194},
    {"rider_id": "bob",    "lat": 37.7800, "lon": -122.4150},
    {"rider_id": "carol",  "lat": 37.7650, "lon": -122.4300},
    {"rider_id": "dave",   "lat": 37.7900, "lon": -122.4000},
    {"rider_id": "eve",    "lat": 37.7600, "lon": -122.4500},
    {"rider_id": "frank",  "lat": 37.8000, "lon": -122.3900},
    {"rider_id": "grace",  "lat": 37.7400, "lon": -122.4700},
]

USER = {
    "lat": round(random.uniform(*LAT_RANGE), 4),
    "lon": round(random.uniform(*LON_RANGE), 4),
}
RADIUS_KM = 5.0

STATUS_ICON = {"AVAILABLE": "🟢", "MATCHING": "🟡", "BOOKED": "🔴"}

# shared set of matched rider IDs — movement threads check this before moving
matched_riders: set[str] = set()
matched_lock = threading.Lock()
print_lock = threading.Lock()


def sep(char="-", width=66):
    print(char * width)


def log(msg: str):
    with print_lock:
        print(msg)


def clear_riders():
    existing = requests.get(f"{BASE}/riders").json().get("riders", [])
    for r in existing:
        requests.delete(f"{BASE}/riders/{r['rider_id']}")


def register_riders():
    sep("=")
    print("STEP 1 — Register all riders (status: AVAILABLE)")
    sep()
    for rider in RIDERS:
        resp = requests.post(f"{BASE}/riders/register", json=rider).json()
        icon = STATUS_ICON.get(resp["status"], "?")
        print(f"  {resp['rider_id']:8s}  {icon} {resp['status']:<12}  ({resp['lat']}, {resp['lon']})")


def rider_movement_thread(rider: dict, stop_event: threading.Event):
    lat = rider["lat"]
    lon = rider["lon"]
    rider_id = rider["rider_id"]

    while not stop_event.is_set():
        stop_event.wait(MOVE_INTERVAL)
        if stop_event.is_set():
            break

        with matched_lock:
            if rider_id in matched_riders:
                break  # frozen once matched

        lat = round(lat + random.uniform(-MOVE_DELTA, MOVE_DELTA), 4)
        lon = round(lon + random.uniform(-MOVE_DELTA, MOVE_DELTA), 4)
        # clamp to bounding box
        lat = max(LAT_RANGE[0], min(LAT_RANGE[1], lat))
        lon = max(LON_RANGE[0], min(LON_RANGE[1], lon))

        requests.patch(f"{BASE}/riders/{rider_id}/position", json={"lat": lat, "lon": lon})
        log(f"  [move] {rider_id:8s}  → ({lat}, {lon})")


def show_statuses(label="Current rider statuses"):
    sep()
    print(label)
    sep()
    riders = requests.get(f"{BASE}/riders").json().get("riders", [])
    for r in sorted(riders, key=lambda x: x["rider_id"]):
        icon = STATUS_ICON.get(r["status"], "?")
        print(f"  {r['rider_id']:8s}  {icon} {r['status']:<12}  ({round(float(r['lat']), 4)}, {round(float(r['lon']), 4)})")


def run_match(round_num: int):
    with print_lock:
        sep("=")
        print(f"STEP {round_num + 1} — Match round {round_num}  |  user @ ({USER['lat']}, {USER['lon']}), radius={RADIUS_KM} km")
        sep()

    resp = requests.post(f"{BASE}/match", json={**USER, "radius_km": RADIUS_KM}).json()
    matched = resp.get("matched")
    matches = resp.get("matches", [])

    with print_lock:
        if not matches:
            print("  No AVAILABLE riders within radius.")
            return False

        print(f"  {'Rank':<6}{'Rider':<10}{'Distance (km)':<16}{'Status'}")
        sep()
        for i, m in enumerate(matches, 1):
            icon = STATUS_ICON.get(m["status"], "?")
            marker = "  <<< MATCHED" if m == matched else ""
            print(f"  {i:<6}{m['rider_id']:<10}{m['distance_km']:<16}{icon} {m['status']}{marker}")
        print(f"\n  Matched rider : {matched['rider_id']}  →  status is now {STATUS_ICON['MATCHING']} MATCHING")

    with matched_lock:
        matched_riders.add(matched["rider_id"])

    return True


if __name__ == "__main__":
    clear_riders()
    register_riders()
    show_statuses("Initial statuses (all AVAILABLE)")

    stop_event = threading.Event()
    threads = [
        threading.Thread(target=rider_movement_thread, args=(rider, stop_event), daemon=True)
        for rider in RIDERS
    ]
    for t in threads:
        t.start()

    print(f"\n  [Riders moving every {MOVE_INTERVAL}s — match rounds every {ROUND_INTERVAL}s]\n")

    for round_num in range(1, 4):
        time.sleep(ROUND_INTERVAL)
        has_match = run_match(round_num)
        if not has_match:
            break

    stop_event.set()
    for t in threads:
        t.join()

    show_statuses("Final statuses after 3 match rounds")
    sep("=")
