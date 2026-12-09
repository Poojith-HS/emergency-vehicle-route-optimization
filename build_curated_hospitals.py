import json
import time
import urllib.parse
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

HOSPITALS = [
    ("Apollo Hospitals", "Bannerghatta Road"),
    ("Apollo Speciality Hospital", "Jayanagar"),
    ("Apollo Hospital", "Seshadripuram"),
    ("Aster CMI Hospital", "Hebbal"),
    ("Aster RV Hospital", "JP Nagar"),
    ("Aster Whitefield Hospital", "Whitefield"),
    ("Bangalore Baptist Hospital", "Hebbal"),
    ("The Bangalore Hospitals", "Basavanagudi"),
    ("BGS Gleneagles Hospital", "Kengeri"),
    ("Bhagwan Mahaveer Jain Hospital", "Vasanth Nagar"),
    ("Bowring and Lady Curzon Hospital", "Shivajinagar"),
    ("Cloudnine Hospital", "Jayanagar"),
    ("Cloudnine Hospital", "Old Airport Road"),
    ("Cytecare Hospitals", "Yelahanka"),
    ("Fortis Hospital", "Bannerghatta Road"),
    ("Fortis Hospital", "Cunningham Road"),
    ("Fortis Hospital", "Nagarbhavi"),
    ("HCG Cancer Hospital", "Sampangiram Nagar"),
    ("HOSMAT Hospital", "Magrath Road"),
    ("HOSMAT Hospital", "Hennur"),
    ("Kidwai Memorial Institute of Oncology", "Hosur Road"),
    ("M S Ramaiah Memorial Hospital", "Mathikere"),
    ("Mallya Hospital", "Vittal Mallya Road"),
    ("Manipal Hospital", "Old Airport Road"),
    ("Manipal Hospital", "Yeshwanthpur"),
    ("Manipal Hospital", "Whitefield"),
    ("Manipal Hospital", "Hebbal"),
    ("Manipal Hospital", "Jayanagar"),
    ("Manipal Hospital", "Sarjapur Road"),
    ("Manipal Hospital", "Varthur Road"),
    ("Mazumdar Shaw Medical Centre", "Bommasandra"),
    ("Narayana Institute of Cardiac Sciences", "Bommasandra"),
    ("Narayana Multispeciality Hospital", "HSR Layout"),
    ("Narayana Hospital", "Banashankari"),
    ("NIMHANS", "Hosur Road"),
    ("NU Hospitals", "Rajajinagar"),
    ("People Tree Hospitals", "Yeshwanthpur"),
    ("Prakriya Hospitals", "Nagasandra"),
    ("Rainbow Children's Hospital", "Marathahalli"),
    ("Sagar Hospitals", "Banashankari"),
    ("Sakra World Hospital", "Devarabeesanahalli"),
    ("Sparsh Hospital", "Infantry Road"),
    ("Sparsh Hospital", "Yeshwanthpur"),
    ("Sri Jayadeva Institute of Cardiovascular Sciences", "Bannerghatta Road"),
    ("St John's Medical College Hospital", "Koramangala"),
    ("Victoria Hospital", "KR Market"),
    ("Vydehi Institute of Medical Sciences", "Whitefield"),
]

OUTPUT = Path(__file__).resolve().parent / "backend" / "datasets" / "hospitals.json"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

if OUTPUT.exists():
    backup = OUTPUT.with_name("hospitals_before_curated.json")
    if not backup.exists():
        backup.write_text(OUTPUT.read_text(encoding="utf-8"), encoding="utf-8")
        print("Previous dataset backed up.")

results = []
failed = []

for index, (name, area) in enumerate(HOSPITALS, start=1):
    query = f"{name}, {area}, Bengaluru, Karnataka, India"
    params = urllib.parse.urlencode({
        "q": query,
        "format": "jsonv2",
        "limit": 1,
        "countrycodes": "in"
    })
    url = "https://nominatim.openstreetmap.org/search?" + params
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "BengaluruEmergencyRouteProject/1.0 (educational project)"}
    )

    try:
        with urllib.request.urlopen(request, timeout=25) as response:
            data = json.loads(response.read().decode("utf-8"))

        if not data:
            failed.append(query)
            print(f"[{index}/{len(HOSPITALS)}] NOT FOUND: {query}")
        else:
            item = data[0]
            results.append({
                "name": name,
                "location": area,
                "display_name": f"{name} - {area}",
                "lat": float(item["lat"]),
                "lon": float(item["lon"]),
                "address": item.get("display_name", ""),
                "source": "OpenStreetMap"
            })
            print(f"[{index}/{len(HOSPITALS)}] FOUND: {name} - {area}")

    except Exception as error:
        failed.append(query)
        print(f"[{index}/{len(HOSPITALS)}] ERROR: {query} ({error})")

    time.sleep(1.1)

results.sort(key=lambda h: h["display_name"].casefold())

payload = {
    "source": "Curated list of well-known Bengaluru hospital branches; coordinates from OpenStreetMap",
    "license": "OpenStreetMap data: Open Database License (ODbL)",
    "retrieved_at": datetime.now(timezone.utc).isoformat(),
    "count": len(results),
    "hospitals": results,
    "unmatched": failed
}

OUTPUT.write_text(
    json.dumps(payload, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("\n-----------------------------------")
print("CURATED HOSPITAL DATASET CREATED")
print("Successfully located:", len(results))
print("Could not locate:", len(failed))
print("Saved to:", OUTPUT)
print("-----------------------------------")

if failed:
    print("\nPlease review these unmatched branches:")
    for item in failed:
        print("-", item)
