from pathlib import Path
import re

root = Path.cwd()

# 1. Flask backend
p = root / "backend" / "app.py"
s = p.read_text(encoding="utf-8")

if "HOSPITALS_PATH" not in s:
    s = s.replace(
        "import time\n",
        "import time\nimport json\n",
        1
    )
    s = s.replace(
        'GRAPH_PATH = Path(__file__).resolve().parent.parent / "datasets" / "bengaluru_roads_expanded.graphml"\n',
        'GRAPH_PATH = Path(__file__).resolve().parent.parent / "datasets" / "bengaluru_roads_expanded.graphml"\n'
        'HOSPITALS_PATH = Path(__file__).resolve().parent / "datasets" / "hospitals.json"\n',
        1
    )

if '@app.route("/api/hospitals"' not in s:
    marker = '@app.route("/", methods=["GET"])'
    endpoint = '''@app.route("/api/hospitals", methods=["GET"])
def hospital_directory():
    try:
        with HOSPITALS_PATH.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return jsonify({
            "status": "success",
            "count": len(data.get("hospitals", [])),
            "source": data.get("source", "OpenStreetMap contributors"),
            "license": data.get("license", "ODbL"),
            "hospitals": data.get("hospitals", [])
        })
    except (OSError, json.JSONDecodeError) as error:
        return jsonify({"status": "error", "message": "Hospital directory could not be loaded."}), 500


'''
    if marker not in s:
        raise SystemExit("Could not find Flask home route. No backend changes saved.")
    s = s.replace(marker, endpoint + marker, 1)

p.write_text(s, encoding="utf-8")
print("Updated backend/app.py")

# 2. Frontend API service
p = root / "frontend" / "src" / "services" / "api.js"
s = p.read_text(encoding="utf-8")

if "export async function getHospitals()" not in s:
    s = s.replace(
        "export async function getIncidents() {",
        '''export async function getHospitals() {
  const response = await fetch(`${API_BASE_URL}/api/hospitals`)
  const data = await response.json()
  if (!response.ok) throw new Error(data.message || "Could not load hospitals")
  return data.hospitals || []
}

export async function getIncidents() {''',
        1
    )

p.write_text(s, encoding="utf-8")
print("Updated frontend/src/services/api.js")

# 3. React application
p = root / "frontend" / "src" / "App.jsx"
s = p.read_text(encoding="utf-8")

s = s.replace(
    "calculateBestRoute, searchLocations, getIncidents, createIncident, deleteIncident",
    "calculateBestRoute, searchLocations, getHospitals, getIncidents, createIncident, deleteIncident",
    1
)

# Remove the old hardcoded 10-hospital array.
s, n = re.subn(r"const HOSPITALS = \[.*?\]\s*", "", s, count=1, flags=re.S)
if n != 1:
    raise SystemExit("Could not identify the old HOSPITALS array. Frontend file not saved.")

s = s.replace(
    'const [destination, setDestination] = useState({ lat: HOSPITALS[0].lat, lon: HOSPITALS[0].lon })',
    'const [destination, setDestination] = useState({ lat: "12.9634", lon: "77.5746" })',
    1
)
s = s.replace(
    'const [destinationName, setDestinationName] = useState(HOSPITALS[0].name)',
    'const [destinationName, setDestinationName] = useState("Victoria Hospital")',
    1
)

if "const [hospitals, setHospitals] = useState([])" not in s:
    s = s.replace(
        'const [originSuggestions, setOriginSuggestions] = useState([])',
        'const [hospitals, setHospitals] = useState([])\n  const [originSuggestions, setOriginSuggestions] = useState([])',
        1
    )

old_effect = 'useEffect(() => { getIncidents().then(setIncidents).catch(err => setError(err.message)) }, [])'
new_effect = '''useEffect(() => {
    getIncidents().then(setIncidents).catch(err => setError(err.message))
    getHospitals().then(list => {
      setHospitals(list)
      if (list.length) {
        setDestination({ lat: String(list[0].lat), lon: String(list[0].lon) })
        setDestinationName(list[0].name)
      }
    }).catch(err => setError(err.message))
  }, [])'''

if old_effect in s:
    s = s.replace(old_effect, new_effect, 1)
elif "getHospitals().then" not in s:
    raise SystemExit("Could not find the initial data-loading effect. Frontend file not saved.")

s = s.replace("HOSPITALS.find(item =>", "hospitals.find(item =>")
s = s.replace("{HOSPITALS.map(h =>", "{hospitals.map(h =>")

# Remove the destination's online search box; keep the origin search untouched.
s, n = re.subn(
    r'\s*<label>Or search hospital / location</label>.*?(?=\s*<small className="selected-location">)',
    "",
    s,
    count=1,
    flags=re.S
)
if n != 1:
    raise SystemExit("Could not identify destination search UI. Frontend file not saved.")

s = s.replace(
    '<label>Select from hospital list</label>',
    '<label>Select destination hospital (100 Bengaluru entries)</label>',
    1
)

p.write_text(s, encoding="utf-8")
print("Updated frontend/src/App.jsx")
print("All three files updated.")
