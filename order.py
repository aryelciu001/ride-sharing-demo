#!/usr/bin/env python3
import random
import sys
import requests

BASE = "http://localhost:8000"

LAT_RANGE = (37.74, 37.81)
LON_RANGE = (-122.45, -122.38)
RADIUS_KM = 5.0

STATUS_ICON = {"AVAILABLE": "🟢", "MATCHING": "🟡", "BOOKED": "🔴"}

lat = round(random.uniform(*LAT_RANGE), 4)
lon = round(random.uniform(*LON_RANGE), 4)

print(f"\nUser location  : ({lat}, {lon})")
print(f"Search radius  : {RADIUS_KM} km")
print("-" * 50)

resp = requests.post(f"{BASE}/match", json={"lat": lat, "lon": lon, "radius_km": RADIUS_KM})
body = resp.json()
matched = body.get("matched")
matches = body.get("matches", [])

if not matched:
    print("No available drivers nearby.")
    sys.exit(0)

print(f"\nOrder placed! Matched driver:\n")
print(f"  Driver   : {matched['rider_id']}")
print(f"  Distance : {matched['distance_km']} km")
print(f"  Status   : {STATUS_ICON['MATCHING']} MATCHING")
print(f"  Location : ({round(float(matched['lat']), 4)}, {round(float(matched['lon']), 4)})")

if len(matches) > 1:
    print(f"\nOther drivers in range ({len(matches) - 1}):\n")
    print(f"  {'Driver':<10}{'Distance (km)':<16}{'Status'}")
    print("  " + "-" * 38)
    for m in matches[1:]:
        icon = STATUS_ICON.get(m["status"], "?")
        print(f"  {m['rider_id']:<10}{m['distance_km']:<16}{icon} {m['status']}")

print()
