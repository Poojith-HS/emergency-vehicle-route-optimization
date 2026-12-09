import json
import re
import time
import urllib.request
import urllib.parse
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
RAW_DIR = ROOT / "datasets"
OUTPUT_DIR = ROOT / "backend" / "datasets"

RAW_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

RAW_FILE = RAW_DIR / "bengaluru_hospitals_raw.json"
OUTPUT_FILE = OUTPUT_DIR / "hospitals.json"

# Recognizable hospital names and hospital groups.
KNOWN_NAMES = [
    "apollo", "aster", "baptist", "bhagwan mahaveer",
    "bgs", "gleneagles", "bowring", "cloudnine",
    "cytecare", "fortis", "hcg", "hosmat",
    "jayadeva", "kidwai", "kims", "ramaiah",
    "mallya", "manipal", "mazumdar shaw", "narayana",
    "nimhans", "nu hospitals", "people tree", "prakriya",
    "rainbow", "sagar hospitals", "sakra", "sankara",
    "sparsh", "st john", "st. john", "victoria",
    "vydehi", "minto", "nethradhama",
    "narayana nethralaya", "motherhood"
]

EXCLUDE_WORDS = [
    "blood bank", "diagnostic centre", "diagnostic center",
    "medical store", "pharmacy", "clinic"
]

query = """
[out:json][timeout:180];
(
  nwr["amenity"="hospital"](12.70,77.30,13.25,77.90);
  nwr["healthcare"="hospital"](12.70,77.30,13.25,77.90);
);
out center tags;
"""

url = "https://overpass-api.de/api/interpreter"
request = urllib.request.Request(
    url,
    data=urllib.parse.urlencode({"data": query}).encode(),
    headers={"User-Agent": "BengaluruEmergencyRouteAcademicProject/1.0"}
)

print("Downloading the complete Bengaluru hospital dataset...")

with urllib.request.urlopen(request, timeout=240) as response:
    raw = json.loads(response.read().decode("utf-8"))

# Preserve the complete original response.
RAW_FILE.write_text(
    json.dumps(raw, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("Raw source saved:", RAW_FILE)
print("Total OpenStreetMap records:", len(raw.get("elements", [])))

hospitals = []
seen = set()

for item in raw.get("elements", []):
    tags = item.get("tags", {})
    original_name = (tags.get("name") or tags.get("name:en") or "").strip()

    if not original_name:
        continue

    lower_name = original_name.casefold()

    if any(word in lower_name for word in EXCLUDE_WORDS):
        continue

    if not any(word in lower_name for word in KNOWN_NAMES):
        continue

    if "lat" in item and "lon" in item:
        lat, lon = item["lat"], item["lon"]
    elif "center" in item:
        lat = item["center"]["lat"]
        lon = item["center"]["lon"]
    else:
        continue

    area = (
        tags.get("addr:suburb")
        or tags.get("addr:neighbourhood")
        or tags.get("addr:city_district")
        or tags.get("addr:district")
        or tags.get("addr:quarter")
        or ""
    )

    address_parts = [
        tags.get("addr:housenumber"),
        tags.get("addr:street"),
        area,
        tags.get("addr:postcode"),
        tags.get("addr:city") or "Bengaluru"
    ]
    address = ", ".join(part for part in address_parts if part)

    display_name = (
        f"{original_name} - {area}"
        if area else original_name
    )

    key = (lower_name, round(float(lat), 5), round(float(lon), 5))
    if key in seen:
        continue
    seen.add(key)

    hospitals.append({
        # "name" is the dropdown label used by the existing frontend.
        "name": display_name,
        "hospital_name": original_name,
        "location": area,
        "display_name": display_name,
        "address": address or tags.get("addr:full", ""),
        "lat": round(float(lat), 7),
        "lon": round(float(lon), 7),
        "osm_id": item["id"],
        "osm_type": item["type"],
        "source": f"https://www.openstreetmap.org/{item['type']}/{item['id']}"
    })

hospitals.sort(key=lambda h: h["display_name"].casefold())

payload = {
    "source": "OpenStreetMap contributors; curated by recognized hospital names",
    "license": "Open Database License (ODbL)",
    "retrieved_at": datetime.now(timezone.utc).isoformat(),
    "raw_record_count": len(raw.get("elements", [])),
    "count": len(hospitals),
    "hospitals": hospitals
}

# Preserve the previous dataset before replacing it.
if OUTPUT_FILE.exists():
    backup = OUTPUT_DIR / "hospitals_previous_backup.json"
    if not backup.exists():
        backup.write_text(
            OUTPUT_FILE.read_text(encoding="utf-8"),
            encoding="utf-8"
        )
        print("Previous hospital dataset backed up.")

OUTPUT_FILE.write_text(
    json.dumps(payload, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("\n========== DATASET COMPLETE ==========")
print("Raw records downloaded:", len(raw.get("elements", [])))
print("Curated hospitals:", len(hospitals))
print("Raw file:", RAW_FILE)
print("Application file:", OUTPUT_FILE)
print("======================================")

for hospital in hospitals:
    print(
        hospital["display_name"],
        "|", hospital["lat"],
        "|", hospital["lon"]
    )
