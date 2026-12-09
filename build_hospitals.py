import json
import urllib.request
import urllib.parse
from datetime import datetime, timezone

query = """
[out:json][timeout:120];
(
  nwr["amenity"="hospital"](12.70,77.30,13.25,77.90);
  nwr["healthcare"="hospital"](12.70,77.30,13.25,77.90);
);
out center tags;
"""

url = "https://overpass-api.de/api/interpreter"
data = urllib.parse.urlencode({"data": query}).encode()

req = urllib.request.Request(
    url,
    data=data,
    headers={"User-Agent": "EmergencyRouteOptimizationAcademicProject/1.0"}
)

print("Downloading Bengaluru hospital data from OpenStreetMap...")

with urllib.request.urlopen(req, timeout=180) as response:
    raw = json.loads(response.read().decode("utf-8"))

hospitals = []
seen = set()

for item in raw.get("elements", []):
    tags = item.get("tags", {})
    name = tags.get("name") or tags.get("name:en")

    if not name:
        continue

    if "lat" in item and "lon" in item:
        lat, lon = item["lat"], item["lon"]
    elif "center" in item:
        lat, lon = item["center"]["lat"], item["center"]["lon"]
    else:
        continue

    key = (name.strip().lower(), round(lat, 4), round(lon, 4))
    if key in seen:
        continue
    seen.add(key)

    area = (
        tags.get("addr:suburb")
        or tags.get("addr:neighbourhood")
        or tags.get("addr:district")
        or ""
    )

    address_parts = [
        tags.get("addr:housenumber"),
        tags.get("addr:street"),
        area,
        tags.get("addr:postcode"),
        "Bengaluru"
    ]

    hospitals.append({
        "name": name.strip(),
        "area": area,
        "address": ", ".join(x for x in address_parts if x),
        "lat": round(float(lat), 7),
        "lon": round(float(lon), 7),
        "osm_id": item["id"],
        "osm_type": item["type"],
        "source": f"https://www.openstreetmap.org/{item['type']}/{item['id']}"
    })

hospitals.sort(key=lambda h: (h["name"].casefold(), h["area"].casefold()))

total = len(hospitals)
if total >= 100:
    hospitals = hospitals[:100]

output = {
    "source": "OpenStreetMap contributors",
    "license": "Open Database License (ODbL)",
    "retrieved_at": datetime.now(timezone.utc).isoformat(),
    "count": len(hospitals),
    "hospitals": hospitals
}

import os
os.makedirs("backend/datasets", exist_ok=True)

with open("backend/datasets/hospitals.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print("\nDATASET CREATED")
print("Hospitals found:", total)
print("Hospitals saved:", len(hospitals))
print("File: backend/datasets/hospitals.json")

if total < 100:
    print("WARNING: Fewer than 100 named hospital entries were found.")
