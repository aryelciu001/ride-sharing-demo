#!/usr/bin/env python3
"""
Standalone driver simulator.
- Registers drivers on start
- Each driver updates position every 5s (random walk)
- Main loop prints all drivers' position + status every 5s
- Ctrl+C to stop
"""
import random
import signal
import threading
import time
import requests

BASE = "http://localhost:8000"

LAT_RANGE = (37.74, 37.81)
LON_RANGE = (-122.45, -122.38)
MOVE_DELTA = 0.002   # ~200 m per tick
INTERVAL = 5         # seconds

DRIVERS = [
    {"rider_id": "alice",  "lat": 37.7749, "lon": -122.4194},
    {"rider_id": "bob",    "lat": 37.7800, "lon": -122.4150},
    {"rider_id": "carol",  "lat": 37.7650, "lon": -122.4300},
    {"rider_id": "dave",   "lat": 37.7900, "lon": -122.4000},
    {"rider_id": "eve",    "lat": 37.7600, "lon": -122.4500},
    {"rider_id": "frank",  "lat": 37.8000, "lon": -122.3900},
    {"rider_id": "grace",  "lat": 37.7400, "lon": -122.4700},
]

STATUS_ICON = {"AVAILABLE": "🟢", "MATCHING": "🟡", "BOOKED": "🔴"}

stop_event = threading.Event()


def clamp(val, lo, hi):
    return max(lo, min(hi, val))


def clear_drivers():
    existing = requests.get(f"{BASE}/riders").json().get("riders", [])
    for r in existing:
        requests.delete(f"{BASE}/riders/{r['rider_id']}")


def register_drivers():
    for d in DRIVERS:
        requests.post(f"{BASE}/riders/register", json=d)
    print(f"Registered {len(DRIVERS)} drivers\n")


def move_driver(driver: dict):
    lat = driver["lat"]
    lon = driver["lon"]
    rider_id = driver["rider_id"]

    while not stop_event.wait(INTERVAL):
        # fetch current status — freeze if matched/booked
        resp = requests.get(f"{BASE}/riders").json().get("riders", [])
        status = next((r["status"] for r in resp if r["rider_id"] == rider_id), "AVAILABLE")
        if status in ("MATCHING", "BOOKED"):
            continue

        lat = round(clamp(lat + random.uniform(-MOVE_DELTA, MOVE_DELTA), *LAT_RANGE), 4)
        lon = round(clamp(lon + random.uniform(-MOVE_DELTA, MOVE_DELTA), *LON_RANGE), 4)
        requests.patch(f"{BASE}/riders/{rider_id}/position", json={"lat": lat, "lon": lon})


def print_status_table(tick: int):
    riders = requests.get(f"{BASE}/riders").json().get("riders", [])
    riders_by_id = {r["rider_id"]: r for r in riders}

    print(f"\n[tick {tick:>3}]  {time.strftime('%H:%M:%S')}")
    print(f"  {'Driver':<10}{'Status':<14}{'Lat':<12}{'Lon'}")
    print("  " + "-" * 46)
    for d in DRIVERS:
        r = riders_by_id.get(d["rider_id"])
        if not r:
            continue
        icon = STATUS_ICON.get(r["status"], "?")
        print(f"  {r['rider_id']:<10}{icon} {r['status']:<12}{round(float(r['lat']), 4):<12}{round(float(r['lon']), 4)}")


def main():
    clear_drivers()
    register_drivers()

    threads = [
        threading.Thread(target=move_driver, args=(d,), daemon=True)
        for d in DRIVERS
    ]
    for t in threads:
        t.start()

    tick = 0
    try:
        while True:
            print_status_table(tick)
            tick += 1
            time.sleep(INTERVAL)
    except KeyboardInterrupt:
        print("\nStopping...")
        stop_event.set()
        for t in threads:
            t.join()


if __name__ == "__main__":
    main()
