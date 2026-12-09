import uuid
import osmnx as ox

INCIDENTS = []

FACTORS = {
    "congestion": {"low": 1.5, "medium": 2.5, "high": 4.0},
    "accident": {"low": 2.0, "medium": 4.0, "high": 8.0},
    "blockage": {"low": 1.0, "medium": 1.0, "high": 1.0}
}


def update_graph_weights(G):
    for u, v, key, data in G.edges(keys=True, data=True):
        data["travel_time"] = data.get(
            "base_travel_time",
            data.get("travel_time", 1.0)
        )

    for incident in INCIDENTS:
        factor = FACTORS[incident["type"]][incident["severity"]]

        for u, v, key in incident["affected_edges"]:
            if not G.has_edge(u, v, key):
                continue

            edge = G[u][v][key]

            if incident["type"] == "blockage":
                edge["travel_time"] = 1e12
            else:
                edge["travel_time"] *= factor


def add_incident(G, latitude, longitude, incident_type, severity):
    if incident_type not in FACTORS:
        raise ValueError("Type must be congestion, accident, or blockage.")

    if severity not in ("low", "medium", "high"):
        raise ValueError("Severity must be low, medium, or high.")

    u, v, key = ox.nearest_edges(
        G,
        X=longitude,
        Y=latitude
    )

    affected_edges = [(u, v, key)]

    if G.has_edge(v, u):
        for reverse_key in G[v][u]:
            affected_edges.append((v, u, reverse_key))

    incident = {
        "id": str(uuid.uuid4())[:8],
        "type": incident_type,
        "severity": severity,
        "latitude": latitude,
        "longitude": longitude,
        "affected_edges": affected_edges
    }

    INCIDENTS.append(incident)
    update_graph_weights(G)

    return {
        "id": incident["id"],
        "type": incident_type,
        "severity": severity,
        "latitude": latitude,
        "longitude": longitude,
        "message": "Incident added. Route costs updated."
    }


def remove_incident(G, incident_id):
    global INCIDENTS

    original_count = len(INCIDENTS)
    INCIDENTS = [
        item for item in INCIDENTS
        if item["id"] != incident_id
    ]

    if len(INCIDENTS) == original_count:
        return False

    update_graph_weights(G)
    return True


def get_incidents():
    return [
        {
            "id": item["id"],
            "type": item["type"],
            "severity": item["severity"],
            "latitude": item["latitude"],
            "longitude": item["longitude"]
        }
        for item in INCIDENTS
    ]
