const API_BASE_URL = "http://127.0.0.1:5000"

export async function calculateBestRoute(origin, destination) {
  const response = await fetch(`${API_BASE_URL}/api/best-route`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ origin, destination })
  })
  const data = await response.json()
  if (!response.ok) throw new Error(data.message || "Route calculation failed")
  return data
}

export async function calculateRoute(origin, destination) {
  const response = await fetch(`${API_BASE_URL}/api/route`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ origin, destination, algorithm: "astar" })
  })
  const data = await response.json()
  if (!response.ok) throw new Error(data.message || "Rerouting failed")
  return data
}
export async function searchLocations(query) {
  const response = await fetch(`${API_BASE_URL}/api/geocode?q=${encodeURIComponent(query)}`)
  const data = await response.json()
  if (!response.ok) throw new Error(data.message || "Location search failed")
  return data.results || []
}

export async function getHospitals() {
  const response = await fetch(`${API_BASE_URL}/api/hospitals`)
  const data = await response.json()
  if (!response.ok) throw new Error(data.message || "Could not load hospitals")
  return data.hospitals || []
}

export async function getIncidents() {
  const response = await fetch(`${API_BASE_URL}/api/incidents`)
  const data = await response.json()
  if (!response.ok) throw new Error(data.message || "Could not load incidents")
  return data.incidents
}

export async function createIncident(incident) {
  const response = await fetch(`${API_BASE_URL}/api/incidents`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(incident)
  })
  const data = await response.json()
  if (!response.ok) throw new Error(data.message || "Could not create incident")
  return data.incident
}

export async function deleteIncident(id) {
  const response = await fetch(`${API_BASE_URL}/api/incidents/${id}`, { method: "DELETE" })
  const data = await response.json()
  if (!response.ok) throw new Error(data.message || "Could not remove incident")
  return data
}
