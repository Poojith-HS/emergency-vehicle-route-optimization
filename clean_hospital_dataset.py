import json
import math
import re
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
RAW_FILE = ROOT / "datasets" / "bengaluru_hospitals_raw.json"
OUTPUT_FILE = ROOT / "backend" / "datasets" / "hospitals.json"

if not RAW_FILE.exists():
    raise FileNotFoundError(f"Raw dataset not found: {RAW_FILE}")

raw = json.loads(RAW_FILE.read_text(encoding="utf-8"))

KNOWN = [
    "apollo", "aster", "baptist", "bhagwan mahaveer",
    "bgs", "gleneagles", "bowring", "cloudnine",
    "cytecare", "fortis", "hcg", "hosmat",
    "jayadeva", "kidwai", "kims", "ramaiah",
    "manipal", "mazumdar shaw", "narayana",
    "nimhans", "nu hospitals", "people tree",
    "prakriya", "rainbow", "sagar hospitals",
    "sakra", "sankara", "sparsh", "st john",
    "victoria", "vydehi", "minto", "nethradhama",
    "motherhood"
]

EXCLUDE = [
    "blood bank", "diagnostic", "medical shop",
    "pharmacy", "clinic", "emergency", "opd",
    "department", "radiation", "physiotherapy",
    "screening", "ward", "ashwini block",
    "research centre", "research center",
    "health centre", "health center"
]

GENERIC_AREAS = {
    "bengaluru", "bengaluru urban", "bangalore",
    "karnataka", "india", "mumbai city"
}

def get_area(tags):
    keys = [
        "addr:suburb",
        "addr:neighbourhood",
        "addr:quarter",
        "addr:place",
        "addr:hamlet",
        "addr:city_district",
        "addr:district"
    ]

    for key in keys:
        value = (tags.get(key) or "").strip()
        if value and value.casefold() not in GENERIC_AREAS:
            return value

    return ""

def get_brand(name):
    lower = name.casefold()
    for brand in KNOWN:
        if brand in lower:
            return brand
    return ""

def distance_meters(a, b):
    lat1, lon1 = a
    lat2, lon2 = b
    mean_lat = math.radians((lat1 + lat2) / 2)
    dx = (lon2 - lon1) * 111320 * math.cos(mean_lat)
    dy = (lat2 - lat1) * 111320
    return math.hypot(dx, dy)

candidates = []

for item in raw.get("elements", []):
    tags = item.get("tags", {})
    name = (tags.get("name") or tags.get("name:en") or "").strip()

    if not name:
        continue

    lower = name.casefold()

    if not get_brand(name):
        continue

    if any(word in lower for word in EXCLUDE):
        continue

    if "lat" in item and "lon" in item:
        lat, lon = float(item["lat"]), float(item["lon"])
    elif "center" in item:
        lat = float(item["center"]["lat"])
        lon = float(item["center"]["lon"])
    else:
        continue

    # Keep records inside the Bengaluru search boundary.
    if not (12.70 <= lat <= 13.25 and 77.30 <= lon <= 77.90):
        continue

    area = get_area(tags)
    street = (tags.get("addr:street") or "").strip()

    location = area or street
    display_name = f"{name} - {location}" if location else name

    address_parts = [
        tags.get("addr:housenumber"),
        street,
        area,
        tags.get("addr:postcode"),
        tags.get("addr:city") or "Bengaluru"
    ]
    address = ", ".join(x for x in address_parts if x)

    candidates.append({
        "name": display_name,
        "hospital_name": name,
        "location": location,
        "display_name": display_name,
        "address": address or tags.get("addr:full", ""),
        "lat": round(lat, 7),
        "lon": round(lon, 7),
        "osm_id": item["id"],
        "osm_type": item["type"],
        "source": f"https://www.openstreetmap.org/{item['type']}/{item['id']}",
        "_brand": get_brand(name)
    })

# Prefer the most informative record when the same hospital group
# has multiple mapped objects very close to one another.
candidates.sort(
    key=lambda h: (
        bool(h["location"]),
        bool(h["address"]),
        len(h["hospital_name"])
    ),
    reverse=True
)

hospitals = []

for candidate in candidates:
    duplicate = False

    for saved in hospitals:
        if candidate["_brand"] != saved["_brand"]:
            continue

        distance = distance_meters(
            (candidate["lat"], candidate["lon"]),
            (saved["lat"], saved["lon"])
        )

        if distance < 80:
            duplicate = True
            break

    if not duplicate:

        hospitals.append(candidate)

for hospital in hospitals:
    hospital.pop("_brand", None)

hospitals.sort(key=lambda h: h["display_name"].casefold())

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

if OUTPUT_FILE.exists():
    backup = OUTPUT_FILE.with_name("hospitals_before_quality_cleanup.json")
    if not backup.exists():
        backup.write_text(
            OUTPUT_FILE.read_text(encoding="utf-8"),
            encoding="utf-8"
        )

payload = {
    "source": "OpenStreetMap contributors; curated hospital facilities",
    "license": "Open Database License (ODbL)",
    "retrieved_at": datetime.now(timezone.utc).isoformat(),
    "raw_record_count": len(raw.get("elements", [])),
    "candidate_count": len(candidates),
    "count": len(hospitals),
    "hospitals": hospitals
}

OUTPUT_FILE.write_text(
    json.dumps(payload, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("\n========== CLEAN DATASET ==========")
print("Original OSM records:", len(raw.get("elements", [])))
print("Matching hospital records:", len(candidates))
print("After duplicate removal:", len(hospitals))
print("Saved file:", OUTPUT_FILE)
print("\nHOSPITAL LIST:")

for i, h in enumerate(hospitals, 1):
    print(
        f"{i}. {h['display_name']} | "
        f"{h['lat']}, {h['lon']}"
    )

print("===================================")

