import { useEffect, useMemo, useRef, useState } from "react"
import L from "leaflet"
import { MapContainer, TileLayer, Polyline, CircleMarker, Marker, Popup, useMap, useMapEvents } from "react-leaflet"
import "leaflet/dist/leaflet.css"
import "./App.css"
import { calculateBestRoute, calculateRoute, searchLocations, getHospitals, getIncidents, createIncident, deleteIncident } from "./services/api"

const DEFAULT_ORIGIN = { lat: "12.9767", lon: "77.5713" }
const ambulanceIcon = L.divIcon({ html: '<div class="ambulance-icon">AMB</div>', className: "ambulance-marker", iconSize: [42, 42], iconAnchor: [21, 21] })

function MapUpdater({ coordinates }) {
  const map = useMap()
  useEffect(() => {
    if (coordinates?.length > 1) map.fitBounds(coordinates, { padding: [35, 35] })
  }, [coordinates, map])
  return null
}

function MapClickHandler({ onPick }) {
  useMapEvents({ click(event) { onPick([event.latlng.lat, event.latlng.lng]) } })
  return null
}

function distanceBetween(a, b) {
  const radius = 6371000
  const lat1 = a[0] * Math.PI / 180, lat2 = b[0] * Math.PI / 180
  const dLat = (b[0] - a[0]) * Math.PI / 180, dLon = (b[1] - a[1]) * Math.PI / 180
  const value = Math.sin(dLat / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) ** 2
  return 2 * radius * Math.asin(Math.sqrt(value))
}

function getPointAlongRoute(points, progress) {
  if (!points?.length) return null
  if (points.length === 1) return points[0]
  const lengths = []
  let total = 0
  for (let i = 0; i < points.length - 1; i++) { const d = distanceBetween(points[i], points[i + 1]); lengths.push(d); total += d }
  if (!total) return points[0]
  let remaining = total * Math.max(0, Math.min(1, progress))
  for (let i = 0; i < lengths.length; i++) {
    if (remaining <= lengths[i] || i === lengths.length - 1) {
      const fraction = lengths[i] ? Math.min(1, remaining / lengths[i]) : 0
      return [points[i][0] + (points[i + 1][0] - points[i][0]) * fraction, points[i][1] + (points[i + 1][1] - points[i][1]) * fraction]
    }
    remaining -= lengths[i]
  }
  return points[points.length - 1]
}

function getRoutePrefix(points, progress) {
  if (!points?.length) return []
  if (progress <= 0) return [points[0]]
  if (progress >= 1) return [...points]
  const current = getPointAlongRoute(points, progress)
  const lengths = points.slice(1).map((point, index) => distanceBetween(points[index], point))
  const total = lengths.reduce((sum, value) => sum + value, 0)
  let remaining = total * progress
  const prefix = [points[0]]
  for (let i = 0; i < lengths.length; i++) {
    if (remaining >= lengths[i]) { prefix.push(points[i + 1]); remaining -= lengths[i] }
    else break
  }
  if (current && distanceBetween(prefix[prefix.length - 1], current) > 1) prefix.push(current)
  return prefix
}

function getPathDistanceKm(points) {
  if (!points || points.length < 2) return 0

  let metres = 0

  for (let i = 1; i < points.length; i++) {
    metres += distanceBetween(points[i - 1], points[i])
  }

  return metres / 1000
}

function formatElapsedTime(totalSeconds) {
  const seconds = Math.max(0, Math.floor(totalSeconds || 0))
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const remainingSeconds = seconds % 60

  return [hours, minutes, remainingSeconds]
    .map(value => String(value).padStart(2, "0"))
    .join(":")
}
function App() {
  const [origin, setOrigin] = useState(DEFAULT_ORIGIN)
  const [destination, setDestination] = useState({ lat: "12.9634", lon: "77.5746" })
  const [originName, setOriginName] = useState("Majestic Bus Stand")
  const [originResolvedName, setOriginResolvedName] = useState("Majestic Bus Stand")
  const [destinationName, setDestinationName] = useState("Victoria Hospital")
  const [hospitals, setHospitals] = useState([])
  const [originSuggestions, setOriginSuggestions] = useState([])
  const [destinationSuggestions, setDestinationSuggestions] = useState([])
  const [route, setRoute] = useState(null)
  const [originalRoute, setOriginalRoute] = useState(null)
  const [comparison, setComparison] = useState(null)
  const [incidents, setIncidents] = useState([])
  const [incidentLocation, setIncidentLocation] = useState(null)
  const [pickingIncident, setPickingIncident] = useState(false)
  const [pickingOrigin, setPickingOrigin] = useState(false)
  const [sourceLocationLocked, setSourceLocationLocked] = useState(false)
  const [incidentType, setIncidentType] = useState("congestion")
  const [severity, setSeverity] = useState("medium")
  const [loading, setLoading] = useState(false)
  const [incidentLoading, setIncidentLoading] = useState(false)
  const [rerouting, setRerouting] = useState(false)
  const [needsReroute, setNeedsReroute] = useState(false)
  const [searching, setSearching] = useState("")
  const [error, setError] = useState("")
  const [notice, setNotice] = useState("")
  const [journeyStatus, setJourneyStatus] = useState("idle")
  const [journeyProgress, setJourneyProgress] = useState(0)
  const [vehiclePosition, setVehiclePosition] = useState(null)
  const [journeyOrigin, setJourneyOrigin] = useState(null)
  const [journeyDestination, setJourneyDestination] = useState(null)
  const [completedPath, setCompletedPath] = useState([])
  const [journeyElapsedSeconds, setJourneyElapsedSeconds] = useState(0)
  const journeyStartedAtRef = useRef(null)
  const accumulatedJourneyMsRef = useRef(0)

  const coordinates = route?.coordinates || []
  const completedCoordinates = useMemo(() => {
    if (!coordinates.length || !["running", "paused", "completed"].includes(journeyStatus)) return completedPath
    const livePrefix = getRoutePrefix(coordinates, journeyProgress)
    const combined = [...completedPath]
    for (const point of livePrefix) if (!combined.length || distanceBetween(combined[combined.length - 1], point) > 1) combined.push(point)
    return combined
  }, [completedPath, coordinates, journeyProgress, journeyStatus])

  useEffect(() => {
    getIncidents().then(setIncidents).catch(err => setError(err.message))
    getHospitals().then(list => {
      setHospitals(list)
      if (list.length) {
        setDestination({ lat: String(list[0].lat), lon: String(list[0].lon) })
        setDestinationName(list[0].name)
      }
    }).catch(err => setError(err.message))
  }, [])
  useEffect(() => {
    if (journeyStatus === "running" && coordinates.length > 1) {
      setVehiclePosition(getPointAlongRoute(coordinates, journeyProgress))
    }
  }, [journeyProgress, route, journeyStatus])
  useEffect(() => {
    if (journeyStatus !== "running" || coordinates.length < 2) return
    const timer = setInterval(() => setJourneyProgress(previous => {
      const next = previous + 1 / 500
      if (next >= 1) {
        const elapsed = accumulatedJourneyMsRef.current + (journeyStartedAtRef.current === null ? 0 : Date.now() - journeyStartedAtRef.current)
        accumulatedJourneyMsRef.current = elapsed
        journeyStartedAtRef.current = null
        setJourneyElapsedSeconds(elapsed / 1000)
        setJourneyStatus("completed")
        return 1
      }
      return next
    }), 100)
    return () => clearInterval(timer)
  }, [journeyStatus, route])

  useEffect(() => {
    if (journeyStatus !== "running" || journeyStartedAtRef.current === null) return

    const timer = setInterval(() => {
      const elapsed = accumulatedJourneyMsRef.current +
        (Date.now() - journeyStartedAtRef.current)

      setJourneyElapsedSeconds(elapsed / 1000)
    }, 250)

    return () => clearInterval(timer)
  }, [journeyStatus])
  async function runLocationSearch(kind) {
    const query = kind === "origin" ? originName.trim() : destinationName.trim()
    if (query.length < 3) { setError("Enter at least 3 characters to search."); return }
    setSearching(kind); setError("")
    try {
      const results = await searchLocations(`${query}, Bengaluru, India`)
      if (kind === "origin") setOriginSuggestions(results)
      else setDestinationSuggestions(results)
      if (!results.length) setNotice("No matching locations found. Try a nearby landmark or hospital name.")
    } catch (err) { setError(err.message) }
    finally { setSearching("") }
  }

  function clearPlannedRoute() {
    setRoute(null)
    setComparison(null)
    setJourneyStatus("idle")
    setJourneyProgress(0)
    setVehiclePosition(null)
    setCompletedPath([])
    setJourneyOrigin(null)
    setJourneyDestination(null)
    setNeedsReroute(false)
    setError("")
    setNotice("Location changed. Calculate a new route.")
  }

  function chooseLocation(kind, place) {
    const coords = { lat: String(place.lat), lon: String(place.lon) }
    if (kind === "origin") {
      setOrigin(coords)
      setOriginName(place.name)
      setOriginResolvedName(place.name)
      setOriginSuggestions([])
    } else {
      setDestination(coords)
      setDestinationName(place.name)
      setDestinationSuggestions([])
    }
    clearPlannedRoute()
    setNotice(`${place.name} selected. Calculate a new route.`)
  }

  async function refreshRoute(startPosition = null, fixedEnd = null, useFastRoute = false) {
    const start = startPosition || { lat: Number(origin.lat), lon: Number(origin.lon) }
    const end = fixedEnd || { lat: Number(destination.lat), lon: Number(destination.lon) }
    const result = useFastRoute
      ? await calculateRoute(start, end)
      : await calculateBestRoute(start, end)

    let selected = result.route
    if (startPosition && selected.coordinates.length && distanceBetween([start.lat, start.lon], selected.coordinates[0]) > 0.1) {
      selected = { ...selected, coordinates: [[start.lat, start.lon], ...selected.coordinates] }
    }

    setRoute(selected)
    if (!useFastRoute) setComparison(result.comparison)
    else setComparison(null)
    setJourneyProgress(0)
    if (useFastRoute && startPosition) setVehiclePosition([start.lat, start.lon])
    else setVehiclePosition(null)
    return selected
  }

  function handleMapPick(point) {
    if (pickingIncident) {
      setIncidentLocation(point)
      setNotice(`Incident location selected: ${point[0].toFixed(5)}, ${point[1].toFixed(5)}. You can click again to adjust it.`)
      return
    }

    if (pickingOrigin) {
      chooseLocation("origin", {
        lat: point[0],
        lon: point[1],
        name: "Map selected starting location"
      })
      setNotice(`Starting point selected: ${point[0].toFixed(5)}, ${point[1].toFixed(5)}`)
    }
  }
  async function handleFindRoute(event) {
    event.preventDefault()
    setLoading(true)
    setError("")
    setNotice("")
    setRoute(null)
    setComparison(null)
    setJourneyStatus("idle")
    setJourneyProgress(0)
    setVehiclePosition(null)
    setCompletedPath([])
    setJourneyOrigin(null)
    setJourneyDestination(null)

    try {
      const resolvedOrigin = origin
      const start = { lat: Number(resolvedOrigin.lat), lon: Number(resolvedOrigin.lon) }
      const end = { lat: Number(destination.lat), lon: Number(destination.lon) }
      if (![start.lat, start.lon, end.lat, end.lon].every(Number.isFinite)) {
        throw new Error("The selected origin or destination coordinates are invalid. Please select the location again.")
      }

      const initialRoute = await refreshRoute(start, end)
      setOriginalRoute(initialRoute)
      setJourneyOrigin(start)
      setJourneyDestination(end)
      setNotice("Route calculated. Start the journey when ready.")
    } catch (err) {
      setError(err.message || "Route calculation failed. Please try again.")
      setRoute(null)
      setComparison(null)
    } finally {
      setLoading(false)
      setSearching("")
    }
  }

  function handleStartJourney() {
    if (!route || coordinates.length < 2) { setError("Calculate a route before starting the journey."); return }
    accumulatedJourneyMsRef.current = 0
    journeyStartedAtRef.current = Date.now()
    setJourneyElapsedSeconds(0)
    setError(""); setJourneyProgress(0); setVehiclePosition(coordinates[0]); setCompletedPath([])
    setJourneyOrigin({ ...origin }); setJourneyDestination({ ...destination }); setJourneyStatus("running")
    setNotice("Ambulance journey started. Start and hospital destination are now fixed until reset.")
  }

  async function handleResumeJourney() {
    if (rerouting || incidentLoading) return

    if (!needsReroute) {
      setJourneyStatus("running")
      setNotice("Journey resumed from the paused position.")
      return
    }

    setRerouting(true)
    setError("")
    setNotice("Finding a route around the active incidents...")

    try {
      await recalculateFromCurrentPosition()
      setJourneyStatus("running")
      setNotice("Route updated. Ambulance resumed from its current position.")
    } catch (err) {
      setJourneyStatus("paused")
      setError(err.message)
    } finally {
      setRerouting(false)
    }
  }
  function handleResetJourney() {
    setJourneyStatus("idle"); setJourneyProgress(0); setVehiclePosition(null); setCompletedPath([])
    setNotice("Journey reset. You can now choose new start and destination locations.")
  }

  async function recalculateFromCurrentPosition() {
    const current = vehiclePosition || getPointAlongRoute(coordinates, journeyProgress) || (coordinates.length ? coordinates[0] : null)
    if (!current || !journeyDestination) return
    const prefix = getRoutePrefix(coordinates, journeyProgress)
    const merged = [...completedPath]
    for (const point of prefix) if (!merged.length || distanceBetween(merged[merged.length - 1], point) > 1) merged.push(point)
    setCompletedPath(merged)
    const statusBefore = journeyStatus
    await refreshRoute({ lat: current[0], lon: current[1] }, journeyDestination, true)
    setNeedsReroute(false)
    setVehiclePosition(current)
    setJourneyStatus(statusBefore)
  }

  async function handleAddIncident(event) {
    event.preventDefault()
    setIncidentLoading(true)
    setError("")
    setNotice("")

    try {
      if (!incidentLocation) throw new Error("Click the map to choose the incident location first.")

      const [lat, lon] = incidentLocation
      const created = await createIncident({ lat, lon, type: incidentType, severity })

      setIncidents(previous => [...previous.filter(item => item.id !== created.id), created])

      // Incident is now saved; reset the draft report.
      setIncidentLocation(null)
      setPickingIncident(false)
      setIncidentType("congestion")
      setSeverity("medium")

      if (journeyStatus === "running" && journeyDestination) {
        await recalculateFromCurrentPosition()
        setNotice(`${created.type} added. Remaining route recalculated immediately.`)
      } else if (journeyStatus === "paused" && journeyDestination) {
        setNeedsReroute(true)
        setNotice(`${created.type} added. Route will be recalculated when you resume.`)
      } else if (route && journeyStatus === "idle") {
        await refreshRoute()
        setNotice(`${created.type} added. Route recalculated.`)
      } else {
        setNotice(`${created.type} (${created.severity}) added at the selected map location.`)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setIncidentLoading(false)
    }
  }
  async function handleRemoveIncident(id) {
    setError(""); setNotice("")
    try {
      await deleteIncident(id); setIncidents(await getIncidents())
      if (["running", "paused"].includes(journeyStatus) && journeyDestination) await recalculateFromCurrentPosition()
      else if (route && journeyStatus === "idle") await refreshRoute()
      setNotice("Incident removed. Route recalculated where applicable.")
    } catch (err) { setError(err.message) }
  }

  const progress = Math.round(journeyProgress * 100)
  const travelledDistanceKm = getPathDistanceKm(completedCoordinates)
  const remainingDistanceKm = route ? Math.max(0, route.distance_kilometres * (1 - journeyProgress)) : 0
  const totalJourneyDistanceKm = travelledDistanceKm + remainingDistanceKm
  const remainingEstimateMinutes = route ? Math.max(0, route.estimated_travel_time_minutes * (1 - journeyProgress)) : 0
  const updatedTotalEstimateMinutes = journeyElapsedSeconds / 60 + remainingEstimateMinutes
  const mapBounds = coordinates.length > 1 ? coordinates : [[12.9716, 77.5946]]

  return (
    <main className="dashboard">
      <header className="dashboard-header"><div><h1>Emergency Route Optimization</h1><p>AI-Based Ambulance Navigation System</p></div><span className="system-status">Routing API Ready</span></header>

      

      <section className="control-panel location-panel">
          <h2>Route Planning</h2>
          <form onSubmit={handleFindRoute}>
            <div className="location-fields">
              <div className="field-group">
                <h3>Starting Location</h3>
                <button type="button" onClick={() => {
  if (pickingOrigin) {
    setPickingOrigin(false)
    setSourceLocationLocked(true)
    setNotice("Starting location locked. Use Change Source Location to edit it.")
  } else {
    setSourceLocationLocked(false)
    setPickingOrigin(true)
    setPickingIncident(false)
    setNotice("Click the map to choose the starting location.")
  }
}}>{pickingOrigin ? "Done" : sourceLocationLocked ? "Change Source Location" : "Pick Source Location"}</button><p className="map-instruction">{pickingOrigin ? "Click the map to update the starting point, then click Done to lock it." : sourceLocationLocked ? "Starting location is locked." : "Choose Pick Source Location, then click the map."}</p>
                <small className="selected-location">Selected: {Number(origin.lat).toFixed(5)}, {Number(origin.lon).toFixed(5)}</small>
              </div>
              <div className="field-group">
                <h3>Destination Hospital</h3>
                <label>Select destination hospital</label>
                <select value={`${destination.lat},${destination.lon}`} disabled={loading} onChange={e => { const h = hospitals.find(item => `${item.lat},${item.lon}` === e.target.value); if (h) chooseLocation("destination", { ...h, name: h.name }) }}>
                  {hospitals.map(h => <option key={h.name} value={`${h.lat},${h.lon}`}>{h.name}</option>)}
                </select>
                <small className="selected-location">Selected: {destination.lat}, {destination.lon}</small>
              </div>
            </div>
            <button type="submit" disabled={loading}>{loading ? "Comparing Routes..." : "Find Best Emergency Route"}</button>
          </form>
        </section>

<div className="map-layout">
        <section className="map-section"><h2>Live Route and Incident Map</h2><p className="map-instruction">Use Pick Source Location to set the start. Use Pick incident location to place an incident.</p><div className="map-legend"><span><i className="legend-dot ambulance-dot"></i> Ambulance</span><span><i className="legend-dot route-dot"></i> Remaining route</span><span><i className="legend-dot completed-dot"></i> Completed route</span><span><i className="legend-dot congestion-dot"></i> Congestion</span><span><i className="legend-dot accident-dot"></i> Accident</span><span><i className="legend-dot blockage-dot"></i> Road blockage</span></div>
          <MapContainer center={[12.9716, 77.5946]} zoom={12} scrollWheelZoom className="route-map"><TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" /><MapClickHandler onPick={handleMapPick} />{originalRoute?.coordinates?.length > 1 && <Polyline positions={originalRoute.coordinates} pathOptions={{ color: "#64748b", weight: 4, opacity: 0.45, dashArray: "8 10" }} />}
          {coordinates.length > 1 && <><MapUpdater coordinates={mapBounds} /><Polyline positions={coordinates} pathOptions={{ color: "#0877dc", weight: 6 }} /></>}{completedCoordinates.length > 1 && <Polyline positions={completedCoordinates} pathOptions={{ color: "#16a34a", weight: 6, opacity: 0.9 }} />}{origin && <CircleMarker center={[Number(origin.lat), Number(origin.lon)]} radius={10} pathOptions={{ color: "#075fba", fillColor: "#38bdf8", fillOpacity: 1, weight: 3 }}><Popup>Selected starting point</Popup></CircleMarker>}{journeyOrigin && <CircleMarker center={[Number(journeyOrigin.lat), Number(journeyOrigin.lon)]} radius={8} pathOptions={{ color: "green", fillOpacity: 1 }}><Popup>Original starting point</Popup></CircleMarker>}{journeyDestination && <CircleMarker center={[Number(journeyDestination.lat), Number(journeyDestination.lon)]} radius={8} pathOptions={{ color: "red", fillOpacity: 1 }}><Popup>Fixed hospital destination</Popup></CircleMarker>}{vehiclePosition && journeyStatus !== "idle" && <Marker position={vehiclePosition} icon={ambulanceIcon} zIndexOffset={1000}><Popup><strong>Ambulance</strong><br />Status: {journeyStatus}<br />Progress on current route: {progress}%</Popup></Marker>}{incidentLocation && <CircleMarker center={incidentLocation} radius={10} pathOptions={{ color: "#7c3aed", fillColor: "#a78bfa", fillOpacity: 0.9 }}><Popup>Selected incident location</Popup></CircleMarker>}{incidents.map(incident => <CircleMarker key={incident.id} center={[incident.latitude, incident.longitude]} radius={9} pathOptions={{ color: incident.type === "congestion" ? "orange" : incident.type === "accident" ? "red" : "#222", fillOpacity: 0.85 }}><Popup><strong>{incident.type.toUpperCase()}</strong><br />Severity: {incident.severity}</Popup></CircleMarker>)}</MapContainer>
        </section>

        
      </div>

      <section className="control-panel journey-panel"><h2>Ambulance Journey Controls</h2><div className="journey-buttons">{(journeyStatus === "idle" || journeyStatus === "completed") && <button type="button" onClick={handleStartJourney} disabled={!route}>Start Journey</button>}{journeyStatus === "running" && <button type="button" className="pause-button" onClick={() => { const pausedAt = getPointAlongRoute(coordinates, journeyProgress); if (pausedAt) setVehiclePosition(pausedAt);
const elapsed = accumulatedJourneyMsRef.current + (journeyStartedAtRef.current === null ? 0 : Date.now() - journeyStartedAtRef.current);
accumulatedJourneyMsRef.current = elapsed;
journeyStartedAtRef.current = null;
setJourneyElapsedSeconds(elapsed / 1000);
setJourneyStatus("paused"); setNotice("Journey paused at the current map position.") }}>Pause</button>}{journeyStatus === "paused" && <button type="button" onClick={handleResumeJourney} disabled={rerouting || incidentLoading}>{rerouting ? "Rerouting..." : "Resume"}</button>}<button type="button" className="reset-button" onClick={handleResetJourney} disabled={!route}>Reset</button></div><div className="journey-information"><div className="journey-status"><span>Journey status</span><strong>{journeyStatus.toUpperCase()}</strong></div><div className="journey-status"><span>Progress on current route</span><strong>{progress}%</strong></div></div><div className="progress-track"><div className="progress-fill" style={{ width: `${progress}%` }} /></div>{vehiclePosition && <p className="current-position">Ambulance position: {vehiclePosition[0].toFixed(5)}, {vehiclePosition[1].toFixed(5)}</p>}<p className="estimate-note">Simulated vehicle movement, not live GPS tracking. Original start and hospital destination stay fixed until reset.</p></section>

<aside className="control-panel incident-panel">
  <h2>Incident Controls</h2>
  <div className="incident-panel-layout">
    <section className="incident-report">
      <h3>Incident Report</h3>
      <p>Choose a map location and edit the report. It will be saved only when you press Add Incident.</p>
      <button type="button" onClick={() => setPickingIncident(previous => !previous)}>
        {pickingIncident ? "Stop Picking Location" : "Pick Incident Location"}
      </button>
      <p className="map-instruction">
        {pickingIncident
          ? "Click the map as many times as needed to adjust the location. Add Incident will save the report."
          : "Pick a location, edit the details, then add the incident."}
      </p>

      <form onSubmit={handleAddIncident}>
        <div className="selected-incident-location">
          <strong>Selected map location</strong>
          <span>{incidentLocation ? `${incidentLocation[0].toFixed(5)}, ${incidentLocation[1].toFixed(5)}` : "No incident location picked yet."}</span>
        </div>

        <label>Incident Type</label>
        <select value={incidentType} onChange={e => setIncidentType(e.target.value)}>
          <option value="congestion">Traffic Congestion</option>
          <option value="accident">Accident</option>
          <option value="blockage">Road Blockage</option>
        </select>

        <label>Severity</label>
        <select value={severity} onChange={e => setSeverity(e.target.value)}>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
        </select>

        <button type="submit" disabled={incidentLoading || !incidentLocation}>
          {incidentLoading ? "Adding Incident..." : "Add Incident"}
        </button>
      </form>

      {notice && <p className="success-message">{notice}</p>}
      {error && <p className="error-message">{error}</p>}
    </section>

    <section className="incident-active">
      <h3>Active Incidents ({incidents.length})</h3>
      {incidents.length === 0
        ? <p>No simulated incidents currently active.</p>
        : <div className="incident-list">
            {incidents.map(incident => (
              <div className="incident-item" key={incident.id}>
                <div>
                  <strong>{incident.type.toUpperCase()}</strong>
                  <span>{incident.severity} severity</span>
                  <small>{incident.latitude.toFixed(5)}, {incident.longitude.toFixed(5)}</small>
                </div>
                <button type="button" className="remove-button" onClick={() => handleRemoveIncident(incident.id)}>Remove</button>
              </div>
            ))}
          </div>}
    </section>
  </div>
</aside>
      {route && <div className="route-results"><h3>Selected Route Results</h3><div className="selected-algorithm">Selected algorithm: <strong>{route.algorithm.toUpperCase()}</strong></div><div className="result-grid"><div><span>Remaining Distance</span><strong>{route.distance_kilometres.toFixed(2)} km</strong></div><div><span>Estimated Time</span><strong>{route.estimated_travel_time_minutes.toFixed(2)} min</strong></div><div><span>Route Nodes</span><strong>{route.number_of_nodes}</strong></div><div><span>Algorithm</span><strong>{route.algorithm.toUpperCase()}</strong></div></div><p className="road-types">Road types: {route.road_classes.join(", ")}</p>{comparison && <div className="comparison-panel"><h4>Algorithm Travel-Time Comparison</h4><p>A*: <strong>{comparison.astar.estimated_travel_time_minutes.toFixed(2)} min</strong></p><p>Dijkstra: <strong>{comparison.dijkstra.estimated_travel_time_minutes.toFixed(2)} min</strong></p></div>}<div className="journey-comparison"><h4>Journey Time &amp; Distance Comparison</h4><div className="journey-comparison-grid"><div><span>Original route distance</span><strong>{originalRoute ? `${originalRoute.distance_kilometres.toFixed(2)} km` : "—"}</strong></div><div><span>Original estimated time</span><strong>{originalRoute ? `${originalRoute.estimated_travel_time_minutes.toFixed(1)} min` : "—"}</strong></div><div><span>Actual elapsed time</span><strong>{formatElapsedTime(journeyElapsedSeconds)}</strong></div><div><span>Travelled distance</span><strong>{travelledDistanceKm.toFixed(2)} km</strong></div><div><span>Remaining distance</span><strong>{remainingDistanceKm.toFixed(2)} km</strong></div><div><span>Total journey distance</span><strong>{totalJourneyDistanceKm.toFixed(2)} km</strong></div><div><span>Remaining ETA</span><strong>{remainingEstimateMinutes.toFixed(1)} min</strong></div><div><span>Updated total estimate</span><strong>{updatedTotalEstimateMinutes.toFixed(1)} min</strong></div></div><p className="estimate-note">Total distance combines travelled distance and the remaining active route. ETA uses the current route estimate and measured elapsed time.</p></div><p className="estimate-note">Estimated using ML-predicted road times and simulated incidents, not live traffic.</p></div>}
      <footer><p>Academic prototype | OpenStreetMap road data | ML estimates | Simulated traffic</p></footer>
    </main>
  )
}

export default App
















